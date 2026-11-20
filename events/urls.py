from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("events/", views.browse, name="browse"),
    path("events/<int:pk>/", views.detail, name="event_detail"),
    path("signup/", views.signup, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("events/<int:pk>/register/", views.register, name="register"),
    path("registrations/<int:pk>/cancel/", views.cancel_registration, name="cancel_registration"),
    path("tickets/<uuid:code>/", views.ticket, name="ticket"),
    path("organizer/", views.organizer, name="organizer"),
    path("organizer/events/new/", views.edit_event, name="event_create"),
    path("organizer/events/<int:pk>/edit/", views.edit_event, name="event_edit"),
    path("organizer/events/<int:pk>/participants/", views.participants, name="participants"),
    path("organizer/events/<int:pk>/<str:action>/", views.change_status, name="event_status"),
]
