# EventHub

EventHub is a Django reference prototype for the Computer Science BSc thesis **Web-Based Event Management and Registration Platform**. It supports university event discovery, online registration and digital tickets, organizer dashboards, and Django administration.

## Start locally

Install Python 3.12. On Windows, run `start.bat` to create the virtual environment, install dependencies, apply migrations and start Django. Run `start.bat --demo` to include demo data.

On macOS or Linux, from the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo  # optional
python manage.py runserver
```

Open <http://127.0.0.1:8000/> to explore events or <http://127.0.0.1:8000/admin/> to manage data. Without demo data, create an administrator with `python manage.py createsuperuser`. In Django admin, add categories and set an existing user's role to Organizer before creating an event. Public signup creates a participant.

## Development-only demo

Run `python manage.py seed_demo` once to add 12 fictional events and sample registrations. Rerunning it on an untouched demo database preserves existing dates, passwords and bookings. To get a newly dated demo without disturbing an existing database, point `EVENTHUB_DB_PATH` at a new SQLite file and rerun migrations and the seed command.

All demo accounts initially use the password `EventHub-Demo-2026!`.

| Username | Access |
| --- | --- |
| `demo_participant` | Participant with upcoming and past registrations |
| `demo_attendee` | Second participant |
| `demo_organizer` | Organizer of all fictional events |
| `demo_admin` | Django administrator |

Try logging in as a participant, booking a seat, opening the digital ticket and cancelling from **Dashboard**. Then log in as the organizer and inspect occupancy and the participant list.

## Configuration and checks

Event times use `Europe/Budapest` by default. Set `EVENTHUB_TIME_ZONE` to select another IANA timezone. Set `EVENTHUB_DB_PATH` to use a different SQLite file. For local development, Django generates an ignored signing key in `.eventhub-key`; `DJANGO_SECRET_KEY` overrides it. `DJANGO_DEBUG=0` disables debug and demo seeding. `DJANGO_ALLOWED_HOSTS` accepts a comma-separated list of hostnames.

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The reference setup targets local development. Tickets are printable UUID-based confirmations. There is no email delivery or ticket scanning workflow. Bootstrap and the SVG artwork are served from the repository.

See [PROJECT_SPEC.md](PROJECT_SPEC.md) for requirements and [PROJECT_STATUS.md](PROJECT_STATUS.md) for verification and handover notes.
