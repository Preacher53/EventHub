from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from events.models import Category, Event, User

DEMO_PASSWORD = "EventHub-Demo-2026!"

# Slug, display name, first example, second example.
PROGRAMME = [
    ("tech", "Technology", ("Campus Hack Night", "Innovation Lab", "Build a small project in teams with student mentors and a closing demo session."),
     ("Intro to Ethical AI", "Computer Science Studio", "Discuss practical examples of bias, transparency and accountability in student AI projects.")),
    ("arts", "Arts & Culture", ("Open Studio: Printmaking", "Visual Arts Workshop", "Learn a simple relief-printing technique and make a print to take home."),
     ("Campus Cinema Club", "Media Screening Room", "Watch a student-curated short film programme and stay for a discussion with the makers.")),
    ("campus", "Campus Life", ("Coffee & Conversation", "Student Union Café", "Meet students from other departments over coffee and informal conversation."),
     ("International Student Meetup", "Global Commons", "Meet peers and swap recommendations for getting settled on campus.")),
    ("career", "Career", ("Design Your Career", "Graduate Futures Centre", "Meet alumni and map out the skills you want to develop before your first graduate role."),
     ("CV Clinic", "Careers Lab", "Bring a draft CV for peer feedback and a short recruiter-led session.")),
    ("sports", "Sports & Wellness", ("Sunset Campus Run", "North Gate", "Join a friendly five-kilometre run at a conversational pace."),
     ("Mindful Movement", "Recreation Studio", "Take a guided movement break suitable for students of all experience levels.")),
    ("academic", "Academic", ("Research in 180 Seconds", "Library Auditorium", "Hear students explain their research in three minutes and vote for the audience favourite."),
     ("Library Research Bootcamp", "Central Library", "Learn how to locate journal articles and organise references for your next assignment.")),
]


class Command(BaseCommand):
    help = "Create fictional development accounts, 12 events, and sample bookings."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data may only be created with DJANGO_DEBUG=1.")

        organizer = self.account("demo_organizer", "Avery", "Morgan", User.Role.ORGANIZER)
        participant = self.account("demo_participant", "Taylor", "Lee", User.Role.PARTICIPANT)
        peer = self.account("demo_attendee", "Jordan", "Rivera", User.Role.PARTICIPANT)
        self.account("demo_admin", "Casey", "Patel", User.Role.PARTICIPANT, admin=True)

        now = timezone.localtime()
        events = []
        for index, (slug, name, first, second) in enumerate(PROGRAMME):
            category, _ = Category.objects.get_or_create(slug=slug, defaults={"name": name})
            for round_number, (title, venue, description) in enumerate((first, second)):
                offset = index + 3 + 10 * round_number
                if (slug, round_number) == ("academic", 1):
                    offset = -3
                start = (now + timedelta(days=offset)).replace(hour=17, minute=30, second=0, microsecond=0)
                event, created = Event.objects.get_or_create(organizer=organizer, title=title, defaults={
                    "category": category, "description": description, "venue": venue,
                    "starts_at": start, "ends_at": start + timedelta(hours=2),
                    "registration_deadline": start - timedelta(hours=3),
                    "capacity": 24 + index * 8, "status": Event.Status.PUBLISHED, "artwork": slug,
                })
                events.append((event, created))

        for index, attendee in [(0, participant), (2, participant), (11, participant), (0, peer), (4, peer)]:
            event, created = events[index]
            if created:
                event.registrations.create(participant=attendee)

        self.stdout.write(self.style.SUCCESS("Demo data is available (12 fictional events on a clean database)."))

    def account(self, username, first_name, last_name, role, admin=False):
        email = f"{username}@eventhub.example"
        user, created = User.objects.get_or_create(username=username, defaults={
            "email": email, "first_name": first_name, "last_name": last_name,
            "role": role, "is_staff": admin, "is_superuser": admin,
        })
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save(update_fields=["password"])
        elif (user.email, user.role, user.is_staff, user.is_superuser) != (email, role, admin, admin):
            raise CommandError(f"The username {username} belongs to a different account.")
        return user
