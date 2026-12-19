# KforceTech ATS

## Structure
- `frontend/` React + Vite + TypeScript UI
- `backend/` FastAPI API, PostgreSQL migrations, employee management
- `backend/src/` Legacy Express/TypeScript API source; FastAPI is the active backend runtime
- `backups/` backup outputs

## Development
Install the Python backend dependencies from `backend/` with `python -m pip install -r requirements.txt`. Run the backend from `backend/` with `python -m uvicorn app.main:app --app-dir . --host 0.0.0.0 --port 4000 --reload`.

- Swagger UI: `http://localhost:4000/docs`
- ReDoc: `http://localhost:4000/redoc`
- OpenAPI schema: `http://localhost:4000/openapi.json`

For LAN access, run the frontend from `frontend/` with `npm run dev -- --host 0.0.0.0 --port 5173`. Employees open `http://<server-lan-ip>:5173`. Leave `VITE_API_URL` blank to use the frontend's hostname on port 4000, or set it to `http://<server-lan-ip>:4000/api/v1`. The backend allows localhost and RFC1918 IPv4 origins on `FRONTEND_PORT`; configure `LAN_CORS_NETWORKS` in `backend/.env` to narrow those private ranges if needed. `CORS_ORIGINS` is for additional exact origins, not wildcards. Allow inbound TCP ports 4000 and 5173 on the Windows Private profile, limited to the local subnet; do not expose PostgreSQL to employee devices.

See `DEVELOPMENT_PROGRESS.md`.

## Supabase PostgreSQL
Supabase PostgreSQL is used by the FastAPI employee, candidate, approval, notification, dashboard, analytics, and reporting APIs. The React frontend uses the authenticated FastAPI endpoints; the legacy Express source and mock fixture files are retained for reference and are not the active application data store.

Configure `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_NAME`, `SUPABASE_DB_USER`, and `SUPABASE_DB_PASSWORD` in `backend/.env`. Save the official Supabase CA certificate as `backend/certs/prod-ca-2021.crt` and set `SUPABASE_DB_SSL_CA_PATH=./certs/prod-ca-2021.crt`. The PostgreSQL client verifies the certificate; do not disable TLS verification.

The active FastAPI schema is managed with Alembic. After configuring `backend/.env`, run `python -m alembic upgrade head` from `backend/`. The TypeScript migration and seed scripts are for the retained legacy backend and are separate from Alembic.

Run the FastAPI backend from `backend/`; `GET /api/health/supabase/database` checks PostgreSQL connectivity with `SELECT 1`. Candidate PII is not exposed through unauthenticated API routes. The publishable key is used for Supabase Auth; never put a database password or secret/service-role key in frontend code.

## Authentication and employee management
Authentication has exactly two roles: `ADMIN` and `RECRUITER`. Admin accounts can be provisioned from `backend/` with `python -m app.cli create-admin` or created by an authenticated Admin at `POST /api/v1/users/admins`; there is no public registration endpoint. Authenticated Admins create and manage Recruiter accounts under `/api/v1/users/recruiters`. Login uses `POST /api/v1/auth/login` with `login_type`, exactly one of `username` or `email`, and `password`. Refresh tokens rotate at `/api/v1/auth/refresh`; logout revokes the account's active tokens. Use a unique random `JWT_SECRET_KEY` of at least 32 characters in production.

Apply the account-auth migration from `backend/` with `python -m alembic upgrade head`. The migration converts legacy employee roles to `ADMIN` or `RECRUITER` and creates normalized username/email uniqueness indexes plus login-throttle storage.

## Candidate management API
The authenticated `/api/v1/candidates` routes support candidate create, list/search/filter, detail, update, archive, assignment, status, and activity operations. Recruiters see their assigned candidates; all Admin accounts have identical organization-wide access. Resume upload/download/preview and duplicate scan/review are available under `/api/v1/resumes` and `/api/v1/duplicates`. The older `/api/candidates` routes remain for compatibility.

## Approval workflow and analytics
Apply the FastAPI database migrations from `backend/` with `python -m alembic upgrade head`. Approval submission and decisions persist to `public.approvals`; every submission and decision is retained in `public.approval_history`. Candidate stage updates, notifications, and audit records are written in the same PostgreSQL transaction as the approval update.

The workflow API is under `/api/v1`: approvals (`/approvals`), history (`/approval-history`), notifications (`/notifications`), recruiter metrics (`/recruiter-metrics`), dashboards (`/dashboard`), analytics (`/analytics`), reports (`/reports`), and audit logs (`/audit-logs`). Admins make approval decisions and access organization-wide analytics; recruiter reports and histories are scoped to their own candidates. `GET /api/v1/reports/export/excel` downloads a permission-scoped `.xlsx` candidate report. Decision values are `Pending Approval`, `Approved`, `Rejected`, and `Changes Requested`.
