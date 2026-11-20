from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Event, User


class SignupForm(UserCreationForm):
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email"]


class EventForm(forms.ModelForm):
    capacity = forms.IntegerField(min_value=1)

    class Meta:
        model = Event
        fields = ["title", "category", "description", "venue", "starts_at", "ends_at",
                  "registration_deadline", "capacity", "artwork"]
        widgets = {
            field: forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
            for field in ("starts_at", "ends_at", "registration_deadline")
        } | {"description": forms.Textarea(attrs={"rows": 5})}
