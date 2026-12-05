# KforceTech ATS Backend

Backend for the KforceTech Applicant Tracking System API. Supabase Auth
login/session endpoints and CSV/XLSX candidate imports are implemented.
Imports support a validation preview and an explicit, atomic PostgreSQL
confirmation step. Other ATS routers remain endpoint placeholders.

## Technology

- Python 3.14
- FastAPI and Uvicorn
- Pydantic v2 and Pydantic Settings
- SQLAlchemy 2.x and Alembic
- PostgreSQL driver (psycopg 3)
- HTTPX for Supabase Auth API requests
- PyJWT and python-multipart

## Structure

```text
app.py                 FastAPI application and router registration
core/                  Settings, security placeholders, and role definitions
database/              SQLAlchemy base and on-demand engine/session setup
models/ schemas/       Model and request/response schema packages
routers/               Eight ATS endpoint groups
services/              Future business logic
middleware/ utils/     Extension points
docs/                  Collaboration and API documentation
```

## Local setup (Windows PowerShell)

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow it for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Install dependencies and make a local environment file:

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Run the app on `127.0.0.1:8081`:

```powershell
python app.py
```

To enable Uvicorn reload in the current PowerShell session:

```powershell
$env:RELOAD = "true"
python app.py
```

Using `python -m uvicorn app:app --reload --host 127.0.0.1 --port 8081` is
also supported. `python -m` avoids depending on a standalone `uvicorn.exe`
launcher.

Swagger UI: <http://127.0.0.1:8081/docs>  
Health check: <http://127.0.0.1:8081/health>

Most routers still return HTTP 501. Supabase Auth login, logout, refresh, and
current-employee lookup are implemented for active employees linked through
`employees.auth_user_id`. Self-registration and password changes remain
disabled. Candidate import upload requires an authenticated `ADMIN` or
`RECRUITER` employee. `/imports/upload` returns a preview without saving;
only a `RECRUITER` can call `/imports/confirm` to create a pending approval
request. An `ADMIN` must approve the request before any candidates are saved.
Approvals are visible to admins and the requesting employee.

## Database connection

The SQLAlchemy engine uses the Supabase Session Pooler values in the local,
untracked `.env` when configured. Set `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`,
`SUPABASE_DB_NAME`, `SUPABASE_DB_USER`, `SUPABASE_DB_PASSWORD`, and
`SUPABASE_DB_SSL_CA_PATH` from the Supabase dashboard. The CA path is relative
to this backend unless absolute. The engine requires `sslmode=verify-full` and
the configured CA; it does not fall back to unverified TLS. Keep `.env` and
the local `certs/` directory out of version control.

Supabase Auth uses `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from the local
`.env`. The API validates bearer tokens with Supabase Auth and resolves the
employee through the existing `employees.auth_user_id` link. Keep these
settings local and never commit real key values.

The app does not connect at startup or automatically create tables. Apply
`database/migrations/001_create_candidate_import_approvals.sql` in the
Supabase SQL Editor before using import confirmation and approvals. Auth
requests read the employee record; approved import requests write to the
existing `public.candidates` table. `DATABASE_URL` remains available for
existing non-Supabase development configuration when no Supabase pooler
values are set.

Do not put real credentials in `.env.example` or commit `.env`.

## Collaboration

Read [router assignments](docs/ROUTER_ASSIGNMENTS.md) and
[development guidelines](docs/DEVELOPMENT_GUIDELINES.md) before taking an
endpoint. No repository is created, pushed, or committed by this scaffold.

 PROJECT STRUCTURE

Create the following structure:

Kforcetech Project/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── routers/
│   ├── init.py
│   ├── auth.py
│   ├── dashboard.py
│   ├── employees.py
│   ├── leads.py
│   ├── pipeline.py
│   ├── imports.py
│   ├── approvals.py
│   └── activity.py
│
├── models/
│   └── init.py
│
├── schemas/
│   └── init.py
│
├── services/
│   └── init.py
│
├── database/
│   ├── init.py
│   ├── connection.py
│   └── base.py
│
├── middleware/
│   └── init.py
│
├── core/
│   ├── init.py
│   ├── config.py
│   ├── security.py
│   └── permissions.py
│
├── utils/
│   └── init.py
│
└── docs/
├── API_DOCUMENTATION.md
├── ROUTER_ASSIGNMENTS.md
└── DEVELOPMENT_GUIDELINES.md