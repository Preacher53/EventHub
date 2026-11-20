from datetime import timedelta
from io import StringIO

from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Category, Event, Registration, User


class EventWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("organizer", role=User.Role.ORGANIZER)
        cls.other_owner = User.objects.create_user("other", role=User.Role.ORGANIZER)
        cls.alex = User.objects.create_user("alex")
        cls.sam = User.objects.create_user("sam")
        cls.category = Category.objects.create(name="Technology", slug="tech")
        cls.starts = timezone.now() + timedelta(days=2)
        cls.event = Event.objects.create(
            title="Campus Hack Night", organizer=cls.owner, category=cls.category,
            description="A hands-on coding meetup.", venue="Innovation Lab",
            starts_at=cls.starts, ends_at=cls.starts + timedelta(hours=2),
            registration_deadline=cls.starts - timedelta(hours=1), capacity=1,
            status=Event.Status.PUBLISHED,
        )

    def event_url(self, name):
        return reverse(name, args=[self.event.pk])

    def form_data(self, **overrides):
        data = {
            "title": "Design workshop", "category": self.category.pk, "description": "A workshop",
            "venue": "Design Lab", "capacity": 10, "artwork": Event.Artwork.ARTS,
            "starts_at": timezone.localtime(self.starts).strftime("%Y-%m-%dT%H:%M"),
            "ends_at": timezone.localtime(self.starts + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
            "registration_deadline": timezone.localtime(self.starts - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
        }
        return data | overrides

    def test_public_search_category_and_visibility(self):
        self.assertContains(self.client.get(reverse("home")), self.event.title)
        self.assertContains(self.client.get(reverse("browse"), {"q": "innovation", "category": "tech"}), self.event.title)
        self.assertNotContains(self.client.get(reverse("browse"), {"category": "arts"}), self.event.title)
        self.assertContains(self.client.get(self.event_url("event_detail")), "1 of 1 seats available")
        for status in (Event.Status.DRAFT, Event.Status.CANCELLED):
            self.event.status = status
            self.event.save(update_fields=["status"])
            self.assertEqual(self.client.get(self.event_url("event_detail")).status_code, 404)
            self.assertNotContains(self.client.get(reverse("browse")), self.event.title)

    def test_signup_login_and_post_logout(self):
        password = "Fresh-Test-Passphrase-93!"
        self.assertRedirects(self.client.post(reverse("signup"), {
            "username": "new-participant", "email": "student@example.test",
            "password1": password, "password2": password, "role": User.Role.ORGANIZER,
        }), reverse("dashboard"))
        self.assertEqual(User.objects.get(username="new-participant").role, User.Role.PARTICIPANT)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("home"))
        self.assertRedirects(self.client.post(reverse("login"), {
            "username": "new-participant", "password": password,
        }), reverse("dashboard"))

    def test_booking_capacity_confirms_and_uses_unique_ticket(self):
        self.client.force_login(self.alex)
        response = self.client.post(self.event_url("register"), follow=True)
        booking = Registration.objects.get(participant=self.alex)
        url = reverse("ticket", args=[booking.ticket_code])
        self.assertContains(response, "Registration confirmed")
        self.assertContains(response, str(booking.ticket_code))
        self.assertRedirects(self.client.post(self.event_url("register")), url)
        self.assertEqual(Registration.objects.count(), 1)
        self.client.force_login(self.sam)
        self.assertContains(self.client.post(self.event_url("register"), follow=True), "This event is full.")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(Registration.objects.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Registration.objects.create(event=self.event, participant=self.alex)

    def test_cancel_releases_seat_and_rebooking_reissues_ticket(self):
        self.client.force_login(self.alex)
        self.client.post(self.event_url("register"))
        booking = Registration.objects.get(participant=self.alex)
        previous_ticket = booking.ticket_code
        cancel = reverse("cancel_registration", args=[booking.pk])
        self.client.force_login(self.sam)
        self.assertEqual(self.client.post(cancel).status_code, 404)
        self.client.force_login(self.alex)
        self.assertContains(self.client.post(cancel, follow=True), "Registration cancelled")
        self.assertContains(self.client.get(reverse("ticket", args=[previous_ticket])), "ticket invalid")
        self.assertEqual(self.event.remaining_seats, 1)
        self.client.post(self.event_url("register"))
        booking.refresh_from_db()
        self.assertIsNone(booking.cancelled_at)
        self.assertNotEqual(booking.ticket_code, previous_ticket)
        self.assertEqual(self.client.get(reverse("ticket", args=[previous_ticket])).status_code, 404)

    def test_closed_draft_and_cancelled_events_reject_booking(self):
        self.client.force_login(self.alex)
        self.event.registration_deadline = timezone.now() - timedelta(minutes=1)
        self.event.save(update_fields=["registration_deadline"])
        self.assertContains(self.client.post(self.event_url("register"), follow=True), "Registration for this event is closed.")
        for status in (Event.Status.DRAFT, Event.Status.CANCELLED):
            self.event.status = status
            self.event.save(update_fields=["status"])
            self.assertEqual(self.client.post(self.event_url("register")).status_code, 404)
        self.assertFalse(Registration.objects.exists())

    def test_organizer_create_edit_publish_roster_and_cancel(self):
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.post(reverse("event_create"), self.form_data()), reverse("organizer"))
        event = Event.objects.get(title="Design workshop")
        self.assertEqual(event.status, Event.Status.DRAFT)
        self.assertRedirects(self.client.post(reverse("event_edit", args=[event.pk]), self.form_data(venue="Room 20")), reverse("organizer"))
        self.client.post(reverse("event_status", args=[event.pk, "publish"]))
        event.refresh_from_db()
        self.assertEqual((event.status, event.venue), (Event.Status.PUBLISHED, "Room 20"))
        booking = Registration.objects.create(event=event, participant=self.alex)
        self.assertContains(self.client.get(reverse("participants", args=[event.pk])), "alex")
        self.assertContains(self.client.get(reverse("organizer")), "Active registrations")
        self.client.post(reverse("event_status", args=[event.pk, "cancel"]))
        self.assertEqual(self.client.get(reverse("event_detail", args=[event.pk])).status_code, 404)
        self.client.force_login(self.alex)
        self.assertContains(self.client.get(reverse("ticket", args=[booking.ticket_code])), "ticket invalid")
        dashboard = self.client.get(reverse("dashboard"))
        self.assertEqual(list(dashboard.context["upcoming"]), [])
        self.assertEqual(list(dashboard.context["history"]), [booking])

    def test_validation_blocks_inconsistent_dates_and_capacity(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("event_create"), self.form_data(ends_at=self.form_data()["starts_at"]))
        self.assertContains(response, "The event must end after it starts.")
        self.event.capacity = 2
        self.event.save(update_fields=["capacity"])
        Registration.objects.create(event=self.event, participant=self.alex)
        Registration.objects.create(event=self.event, participant=self.sam)
        response = self.client.post(self.event_url("event_edit"), self.form_data(capacity=1))
        self.assertContains(response, "Capacity cannot be lower than the number of active registrations.")
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, "Campus Hack Night")

    def test_dashboard_separates_past_and_upcoming(self):
        active_booking = Registration.objects.create(event=self.event, participant=self.alex)
        two_days_ago = timezone.now() - timedelta(days=2)
        past = Event.objects.create(
            title="Previous workshop", capacity=4, category=self.category, organizer=self.owner,
            venue="Room 5", starts_at=two_days_ago, ends_at=two_days_ago + timedelta(hours=1),
            registration_deadline=two_days_ago, status=Event.Status.PUBLISHED,
        )
        past_booking = Registration.objects.create(event=past, participant=self.alex)
        self.client.force_login(self.alex)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(list(response.context["upcoming"]), [active_booking])
        self.assertEqual(list(response.context["history"]), [past_booking])
        self.assertContains(response, "Completed")

    def test_roles_ownership_csrf_and_post_only(self):
        register = self.event_url("register")
        self.assertIn(reverse("login"), self.client.post(register).url)
        self.client.force_login(self.alex)
        self.assertEqual(self.client.get(reverse("organizer")).status_code, 403)
        self.assertEqual(self.client.get(register).status_code, 405)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.alex)
        self.assertEqual(protected.post(register).status_code, 403)
        self.client.force_login(self.other_owner)
        self.assertEqual(self.client.post(register).status_code, 403)
        self.assertEqual(self.client.get(self.event_url("event_edit")).status_code, 404)
        self.assertEqual(self.client.get(self.event_url("participants")).status_code, 404)
        action = reverse("event_status", args=[self.event.pk, "cancel"])
        self.assertEqual(self.client.post(action).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(action).status_code, 405)


class DemoTests(TestCase):
    @override_settings(DEBUG=True)
    def test_seed_is_repeatable_and_admin_access_is_restricted(self):
        for _ in range(2):
            call_command("seed_demo", stdout=StringIO())
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Category.objects.count(), 6)
        self.assertEqual(Event.objects.count(), 12)
        self.assertEqual(Registration.objects.count(), 5)
        self.assertTrue(self.client.login(username="demo_admin", password="EventHub-Demo-2026!"))
        self.assertContains(self.client.get(reverse("admin:index")), "Registrations")
        booking = Registration.objects.first()
        response = self.client.post(reverse("admin:events_registration_changelist"), {
            "action": "cancel_bookings", "_selected_action": [booking.pk],
        })
        self.assertEqual(response.status_code, 302)
        booking.refresh_from_db()
        self.assertIsNotNone(booking.cancelled_at)
        self.client.force_login(User.objects.get(username="demo_organizer"))
        self.assertIn(reverse("admin:login"), self.client.get(reverse("admin:index")).url)

    @override_settings(DEBUG=False)
    def test_seed_refuses_when_debug_is_disabled(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())
