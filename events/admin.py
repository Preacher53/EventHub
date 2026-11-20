from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils import timezone

from .models import Category, Event, Registration, User


@admin.register(User)
class EventHubUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("EventHub", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("EventHub", {"fields": ("role",)}),)
    list_filter = (*UserAdmin.list_filter, "role")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


class AdminEventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_status = self.instance.status
        if "organizer" in self.fields:
            self.fields["organizer"].queryset = User.objects.filter(role=User.Role.ORGANIZER)

    def clean_status(self):
        status = self.cleaned_data["status"]
        if self.original_status == Event.Status.CANCELLED and status != Event.Status.CANCELLED:
            raise forms.ValidationError("Cancelled events cannot be reopened.")
        if self.original_status == Event.Status.PUBLISHED and status == Event.Status.DRAFT:
            raise forms.ValidationError("Published events can be cancelled or edited.")
        if status == Event.Status.PUBLISHED and self.original_status != status:
            deadline = self.cleaned_data.get("registration_deadline")
            if deadline and deadline <= timezone.now():
                raise forms.ValidationError("Set a future registration deadline before publishing.")
        return status


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    form = AdminEventForm
    list_display = ("title", "organizer", "category", "starts_at", "capacity", "status")
    list_filter = ("status", "category")
    search_fields = ("title", "venue", "organizer__username")


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("participant", "event", "booked_at", "cancelled_at")
    search_fields = ("participant__username", "event__title")
    readonly_fields = ("participant", "event", "ticket_code", "booked_at", "cancelled_at")
    actions = ["cancel_bookings"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Cancel selected registrations", permissions=["change"])
    def cancel_bookings(self, request, queryset):
        count = queryset.active().update(cancelled_at=timezone.now())
        self.message_user(request, f"Cancelled {count} registration(s).")
