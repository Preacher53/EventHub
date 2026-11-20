from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        PARTICIPANT = "participant", "Participant"
        ORGANIZER = "organizer", "Organizer"

    role = models.CharField(max_length=15, choices=Role.choices, default=Role.PARTICIPANT)

    @property
    def is_organizer(self):
        return self.role == self.Role.ORGANIZER


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"

    class Artwork(models.TextChoices):
        TECH = "tech", "Technology"
        ARTS = "arts", "Arts"
        CAMPUS = "campus", "Campus"
        CAREER = "career", "Career"
        SPORTS = "sports", "Sports"
        ACADEMIC = "academic", "Academic"

    organizer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="events")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="events")
    title = models.CharField(max_length=120)
    description = models.TextField()
    venue = models.CharField(max_length=120)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    registration_deadline = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    artwork = models.CharField(max_length=12, choices=Artwork.choices, default=Artwork.CAMPUS)

    class Meta:
        ordering = ["starts_at", "pk"]
        constraints = [
            models.CheckConstraint(condition=Q(capacity__gte=1), name="event_positive_capacity"),
            models.CheckConstraint(condition=Q(ends_at__gt=F("starts_at")), name="event_valid_duration"),
            models.CheckConstraint(condition=Q(registration_deadline__lte=F("starts_at")), name="event_valid_deadline"),
        ]

    def __str__(self):
        return self.title

    @property
    def registered_count(self):
        if hasattr(self, "active_count"):
            return self.active_count
        return self.registrations.active().count()

    @property
    def remaining_seats(self):
        return max(0, self.capacity - self.registered_count)

    @property
    def registration_open(self):
        now = timezone.now()
        return self.status == self.Status.PUBLISHED and now < min(self.starts_at, self.registration_deadline)

    def clean(self):
        errors = {}
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            errors["ends_at"] = "The event must end after it starts."
        if self.starts_at and self.registration_deadline and self.registration_deadline > self.starts_at:
            errors["registration_deadline"] = "Registration must close by the start of the event."
        if self.pk and self.capacity is not None and self.capacity < self.registered_count:
            errors["capacity"] = "Capacity cannot be lower than the number of active registrations."
        if errors:
            raise ValidationError(errors)


class RegistrationQuerySet(models.QuerySet):
    def active(self):
        return self.filter(cancelled_at__isnull=True)


class Registration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    participant = models.ForeignKey(User, on_delete=models.CASCADE, related_name="registrations")
    ticket_code = models.UUIDField(default=uuid4, unique=True, editable=False)
    booked_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    objects = RegistrationQuerySet.as_manager()

    class Meta:
        ordering = ["-booked_at"]
        constraints = [
            models.UniqueConstraint(fields=["event", "participant"], name="registration_one_per_participant"),
        ]

    def __str__(self):
        return f"{self.participant} — {self.event}"

    @property
    def is_valid(self):
        return self.cancelled_at is None and self.event.status == Event.Status.PUBLISHED
