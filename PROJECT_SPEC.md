# EventHub application specification

EventHub is a BSc thesis reference prototype for university event discovery, event administration and attendance registration.

| Audience | Capabilities |
| --- | --- |
| Visitors | Discover and filter published events, view details, sign up and authenticate |
| Participants | Reserve and cancel one seat per event, separate upcoming and historical reservations, access a unique digital ticket |
| Organizers | Draft, edit, publish and cancel their own events, review participant lists and occupancy |
| Administrators | Manage users and roles, categories, events and registrations through Django admin |

Public signup creates participant accounts. Staff assign organizer access. Event registration closes at its deadline or start time. Cancellation frees a seat and invalidates the ticket. An event cancellation closes registration and invalidates its tickets. Completed events and cancelled reservations remain available in personal history. All dates are stored with timezone support. The reference deployment uses SQLite and local static assets. Demo data is fictional and intended for local development.
