# Invoicer (customer credits)

**django-unfold** admin on **Django + SQLite** for automotive parts sales: clients, credit sales (with lines), payments, balances, and reminder **Notifications**. Staff use a **dashboard** at **`/`** for search, charts, and quick payments; **`/admin/`** is the full Django Admin.

## Prerequisites

- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)** on your `PATH`

## First-time setup (Windows)

1. Run **`install.bat`** (`uv sync`, `makemigrations`, `migrate`).
2. Run **`createsuperuser.bat`** (or `uv run python manage.py createsuperuser`).
3. Start with **`run.bat`** (or `uv run python manage.py runserver 127.0.0.1:8000`).

## Daily use

- **Dashboard:** `http://127.0.0.1:8000/` — log in via admin first (`/admin/login/`). Search clients, optional date-range charts/history tables, reminders at the top, register payments on client pages (`/client/<id>/`).
- **`/admin/`** — Clients, Credit sales (lines + payments), Notifications, Payments, Line items.

- Working in admin:
  - **Clients:** search by code, name, or phone from the client changelist search box (Unfold/global search respects model `search_fields`).
  - **Credit sales:** lines (parts), due date; **Payments** inline or via the Payments model; **`remaining_balance`** updates when payments are saved/deleted.
  - **Notifications:** automatic rows for upcoming / due / overdue open credits (`CREDIT_REMINDER_DAYS_BEFORE` in `config/settings.py`). Use actions **Mark dismissed** / **Mark active (restore)**. Reminders sync in the background every ~120 seconds for staff (`ReminderSyncMiddleware`).

Staff-only Django models (**Users**, **Groups**), plus **Content types** and **Admin log entries**, are **unregistered** from the sidebar (see end of `customers/admin.py`). Create users via CLI: `createsuperuser`; manage permissions with `manage.py shell` if needed later.

Email/SMS reminders are **not** included — only saved `Notification` rows in the DB.

## Languages (English / French / Arabic)

`LANGUAGES` and `LocaleMiddleware` are enabled; Unfold/admin UI language behaviour depends on your browser and Django’s language negotiation. Generate and compile messages if you translate admin strings (`makemessages` / `compilemessages`).

## Database

**`db.sqlite3`** at the project root.

## Production

Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, HTTPS, backups.
