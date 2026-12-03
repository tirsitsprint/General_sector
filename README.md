# University General Service Monitor

A monorepo for the Student Union General Service Sector's campus inspection and defect-tracking platform. It follows the supplied SRS: facilities, dormitories, food-service businesses, inspection records, defect follow-up, private notes, reports, and an Africa's Talking-style USSD callback.

## Technology

- **Frontend:** React, Vite, TypeScript, consistent responsive CSS.
- **Backend:** Python, Django, Django REST Framework.
- **Database:** SQLite by default; PostgreSQL through environment configuration.
- **AI:** Deterministic mock analyzer by default, isolated behind a backend adapter with strict output validation.
- **USSD:** Form-encoded POST callback at `/api/ussd/`.

## Repository layout

```text
frontend/                 React + Vite + TypeScript application
backend/config/           Django settings, root URLs, and WSGI entry point
backend/core/              Data models, serializers, API, permissions, and tests
backend/requirements.txt  Python dependencies
.github/workflows/ci.yml  Frontend and backend checks
```

## Run locally (Windows)

In the repository root, install the JavaScript dependencies and start Vite:

```powershell
npm install
npm run dev
```

In a second terminal, set up and start Django:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r backend\requirements.txt
py backend\manage.py makemigrations core
py backend\manage.py migrate
py backend\manage.py createsuperuser
py backend\manage.py runserver
```

Open the Vite URL printed in the first terminal. The Vite development server proxies `/api` requests to Django at `http://127.0.0.1:8000`. Open `http://127.0.0.1:8000/admin/` to manage users, assign sector groups, and maintain backend records. Run `py backend\manage.py createsuperuser` for an account with administrative API access. Standard users need to be assigned one of these groups in Django admin:

- **General Service Administrator:** system-wide record administration.
- **General Service Inspector:** inspections, defect management, and personal notes.
- **Sector Supervisor:** read, review, and manage sector records.

The demo dashboard stores its sample interactions (inspection entries, defect status changes, and personal notes) in the current browser's local storage. The Django API stores authenticated operational records in the database; its health endpoint is public. Production use requires configuring HTTPS, a unique `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and the appropriate `DJANGO_ALLOWED_HOSTS`.

To use PostgreSQL instead of the default SQLite database, set `DB_ENGINE=postgresql` and configure `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`.

## API

Authenticated REST resources are available under `/api/`: `blocks`, `dormitories`, `facility-inspections`, `businesses`, `business-inspections`, `defects`, `defect-updates` (read-only history), and `notes` (private to the signed-in user).

- `GET /api/health/` — public service health check.
- `POST /api/analyze/` — authenticated mock defect analysis; requires `{"description":"..."}`.
- `GET /api/reports/defects.csv` — authenticated, filterable CSV export.
- `POST /api/ussd/` — public, Africa's Talking-style callback accepting `phoneNumber` and `text`. Use `text=1` to list open issues, or `text=2*Location*Description` to report one.
- Defect lists support DRF `search` and `ordering` plus `status`, `category`, `priority`, `block`, `business`, `reported_after`, and `reported_before` filters.

## Checks

```powershell
npm run lint
npm run build
py backend\manage.py check
py backend\manage.py test core
py backend\manage.py makemigrations --check --dry-run
py -m ruff check backend
```
