from functools import wraps
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EventForm, SignupForm
from .models import Category, Event, Registration, User


def event_list():
    return Event.objects.select_related("category", "organizer").annotate(
        active_count=Count("registrations", filter=Q(registrations__cancelled_at__isnull=True)),
    )


def public_events():
    return event_list().filter(status=Event.Status.PUBLISHED)


def home(request):
    return render(request, "events/home.html", {
        "events": public_events().filter(starts_at__gt=timezone.now())[:6],
        "categories": Category.objects.all(),
    })


def browse(request):
    upcoming = public_events().filter(starts_at__gt=timezone.now())
    query = request.GET.get("q", "").strip()[:120]
    category = request.GET.get("category", "")
    if query:
        upcoming = upcoming.filter(
            Q(title__icontains=query) | Q(description__icontains=query) | Q(venue__icontains=query)
        )
    if category:
        upcoming = upcoming.filter(category__slug=category)
    return render(request, "events/browse.html", {
        "events": upcoming, "categories": Category.objects.all(), "query": query,
        "selected_category": category,
    })


def detail(request, pk):
    event = get_object_or_404(public_events(), pk=pk)
    registration = None
    if request.user.is_authenticated:
        registration = event.registrations.active().filter(participant=request.user).first()
    return render(request, "events/detail.html", {"event": event, "registration": registration})


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("dashboard")
    return render(request, "registration/signup.html", {"form": form})


def require_participant(user):
    if user.role != User.Role.PARTICIPANT or user.is_staff:
        raise PermissionDenied


def organizer_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_organizer:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


@login_required
def dashboard(request):
    if request.user.is_organizer:
        return redirect("organizer")
    if request.user.is_staff:
        return redirect("admin:index")
    registrations = request.user.registrations.select_related("event", "event__category")
    now = timezone.now()
    upcoming = Q(cancelled_at__isnull=True, event__status=Event.Status.PUBLISHED,
                 event__ends_at__gt=now)
    return render(request, "events/dashboard.html", {
        "upcoming": registrations.filter(upcoming).order_by("event__starts_at"),
        "history": registrations.exclude(upcoming),
        "dashboard_now": now,
    })


@login_required
@require_POST
@transaction.atomic
def register(request, pk):
    require_participant(request.user)
    event = get_object_or_404(Event, pk=pk, status=Event.Status.PUBLISHED)
    booking = event.registrations.filter(participant=request.user).first()
    if booking and booking.is_valid:
        messages.info(request, "You already have a ticket for this event.")
        return redirect("ticket", code=booking.ticket_code)
    if not event.registration_open:
        messages.error(request, "Registration for this event is closed.")
    elif not event.remaining_seats:
        messages.error(request, "This event is full.")
    else:
        if booking:
            booking.cancelled_at = None
            booking.booked_at = timezone.now()
            booking.ticket_code = uuid4()
            booking.save(update_fields=["cancelled_at", "booked_at", "ticket_code"])
        else:
            booking = event.registrations.create(participant=request.user)
        messages.success(request, "Registration confirmed. Your digital ticket is ready.")
        return redirect("ticket", code=booking.ticket_code)
    return redirect("event_detail", pk=pk)


@login_required
@require_POST
@transaction.atomic
def cancel_registration(request, pk):
    booking = get_object_or_404(
        Registration.objects.select_related("event"), pk=pk, participant=request.user,
    )
    if booking.is_valid and booking.event.starts_at > timezone.now():
        booking.cancelled_at = timezone.now()
        booking.save(update_fields=["cancelled_at"])
        messages.success(request, "Registration cancelled. Your seat has been released.")
    else:
        messages.info(request, "This registration can no longer be cancelled.")
    return redirect("dashboard")


@login_required
def ticket(request, code):
    booking = get_object_or_404(
        Registration.objects.select_related("event"), ticket_code=code, participant=request.user,
    )
    return render(request, "events/ticket.html", {"booking": booking, "now": timezone.now()})


@organizer_required
def organizer(request):
    owned = list(event_list().filter(organizer=request.user))
    return render(request, "events/organizer.html", {
        "events": owned,
        "published_count": sum(event.status == Event.Status.PUBLISHED for event in owned),
        "total_registrations": sum(event.registered_count for event in owned if event.status != Event.Status.CANCELLED),
    })


@organizer_required
def edit_event(request, pk=None):
    if request.method == "POST":
        with transaction.atomic():
            return event_form(request, pk)
    return event_form(request, pk)


def event_form(request, pk):
    event = Event(organizer=request.user)
    if pk is not None:
        event = get_object_or_404(Event, pk=pk, organizer=request.user)
        if event.status == Event.Status.CANCELLED:
            messages.info(request, "Cancelled events cannot be edited.")
            return redirect("organizer")
    form = EventForm(request.POST if request.method == "POST" else None, instance=event)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Event updated." if pk else "Draft created.")
        return redirect("organizer")
    return render(request, "events/event_form.html", {
        "form": form, "editing": pk is not None,
        "time_zone_label": timezone.get_current_timezone_name(),
    })


@organizer_required
@require_POST
@transaction.atomic
def change_status(request, pk, action):
    event = get_object_or_404(Event, pk=pk, organizer=request.user)
    if action == "publish" and event.status == Event.Status.DRAFT:
        if event.registration_deadline <= timezone.now():
            messages.error(request, "Set a future registration deadline before publishing.")
            return redirect("organizer")
        event.status = Event.Status.PUBLISHED
        messages.success(request, "Event published.")
    elif action == "cancel" and event.status != Event.Status.CANCELLED:
        event.status = Event.Status.CANCELLED
        messages.success(request, "Event cancelled. Its tickets are now invalid.")
    else:
        messages.info(request, "That change is unavailable for this event.")
        return redirect("organizer")
    event.save(update_fields=["status"])
    return redirect("organizer")


@organizer_required
def participants(request, pk):
    event = get_object_or_404(event_list(), pk=pk, organizer=request.user)
    return render(request, "events/participants.html", {
        "event": event, "registrations": event.registrations.select_related("participant"),
    })
