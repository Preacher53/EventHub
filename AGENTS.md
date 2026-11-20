# EventHub repository instructions

- Use Django 5.2, SQLite, templates, Bootstrap 5 and vanilla JavaScript. Keep code approachable for BSc readers.
- Read PROJECT_SPEC.md and PROJECT_STATUS.md before major work. Update the status after each milestone with actual commands, outcomes and outstanding work.
- Enforce roles and ownership server-side. Keep event and registration mutations in the existing transaction-aware workflows.
- Commit source and migrations. Keep local databases, virtual environments and secrets out of Git.
- Before handing off, run `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python manage.py test`.
