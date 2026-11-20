# Project status

## Checkpoint 1 · Database, authentication and event management

Implemented the custom Django user, organizer role, categories, events and registrations. Added signup, Django login and logout, organizer ownership checks, admin management and field and database constraints for schedules and capacity. The initial migration applied to the local SQLite database and Django reported zero system-check issues.

## Checkpoint 2 · Registration and dashboards

Implemented capacity-checked booking and cancellation, a one-registration-per-participant database constraint, on-screen confirmation, participant history and private printable UUID tickets. Organizer screens show occupancy and participant records. Publishing opens eligible events and cancelling invalidates their tickets. Updates that can affect capacity run under SQLite's immediate transaction mode.

## Checkpoint 3 · Interface, demo and verification

Implemented the responsive Bootstrap interface, local SVG artwork, searchable and filterable event listings, and mobile navigation. Added the repeatable seed command, pinned Python dependencies, Windows launcher, installation instructions and AI handover documents.

| Check | Actual result |
| --- | --- |
| `python manage.py migrate --noinput` | Initial migrations applied on a clean SQLite database. Repeat run reported no pending migrations. |
| `python manage.py check` | Passed with zero issues. |
| `python manage.py makemigrations --check --dry-run` | Passed. No model changes awaiting migrations. |
| `python manage.py test` | 11 passed. Covers signup, login and logout, search and category filtering, publication and cancellation, roles, ownership, CSRF, capacity, duplicate booking, ticket access, history, admin cancellation and demo seeding. |
| `python manage.py seed_demo` | Ran twice successfully. The test suite independently verified 12 events, 6 categories, 4 accounts and 5 registrations after two runs on a clean database. |
| Concurrent final-seat check | Two authenticated participants submitted concurrently against a fresh file-backed SQLite database. One received a ticket, one received a sold-out response, and exactly one active booking was stored. |
| HTTP and Chromium smoke checks | The seeded homepage and local stylesheet returned HTTP 200. At 1440 px and 390 px, Chromium loaded the hero art and six cards, showed three and one grid columns respectively with no horizontal overflow, and opened the mobile navigation on click. Screenshot capture was unavailable. |

## Limits and next work

- All requested prototype features are implemented. Registration confirmations appear on screen. Tickets are printable identifiers, with email delivery and ticket scanning outside scope.
- Windows startup instructions and `start.bat` are included. The batch script was reviewed but could not be executed in the Linux cloud environment. Verify it on Windows as the next portability check.
- Demo dates are relative to initial seeding and are retained on subsequent runs. Use a fresh SQLite file for a newly dated demo.
- SQLite and Django's development server are the reference setup. Deployment and load benchmarking are outside this prototype.
