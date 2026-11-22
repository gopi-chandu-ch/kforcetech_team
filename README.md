# KforceTech ATS Backend

Scaffold for the KforceTech Applicant Tracking System API. Routers expose
documented endpoint placeholders; business logic, authentication, and database
operations are intentionally not implemented.

## Technology

- Python 3.14
- FastAPI and Uvicorn
- Pydantic v2 and Pydantic Settings
- SQLAlchemy 2.x and Alembic
- PostgreSQL driver (psycopg 3)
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

The routers return HTTP 501 with a temporary response until their assigned
implementation is completed.

## Future PostgreSQL integration

PostgreSQL is not contacted during startup and no tables are created. To enable
the database later:

1. Provide a secure `DATABASE_URL` in the local, untracked `.env`, for example
   `postgresql+psycopg://user:password@localhost:5432/kforcetech`.
2. Add model classes under `models/` deriving from `database.base.Base`.
3. Use `database.connection.get_db` as a FastAPI dependency in services or
   routers.
4. Configure Alembic to load the settings URL and model metadata, then create
   and review migrations before applying them.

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