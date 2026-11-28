# KforceTech ATS

## Structure
- `frontend/` React + Vite + TypeScript UI
- `backend/` Express + TypeScript API, JSON storage, PostgreSQL migrations, uploads
- `backups/` backup outputs

## Development
See `DEVELOPMENT_PROGRESS.md`.

## Supabase PostgreSQL
The API currently stores operational records as local JSON. Supabase PostgreSQL is configured as a separate database integration and does not automatically replace or migrate those JSON files.

Configure `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_NAME`, `SUPABASE_DB_USER`, and `SUPABASE_DB_PASSWORD` in `backend/.env`. Save the official Supabase CA certificate as `backend/certs/prod-ca-2021.crt` and set `SUPABASE_DB_SSL_CA_PATH=./certs/prod-ca-2021.crt`. The PostgreSQL client verifies the certificate; do not disable TLS verification.

From `backend/`, run `npm run db:migrate` to create the ATS schema and `npm run db:seed` to add idempotent fictional demo records. The migration preserves existing data, enables row-level security on application tables, and is tracked in the private `app_private.schema_migrations` schema. The schema covers employees, candidates, interviews, approvals, notifications, and audit logs. TypeScript database interfaces are in `backend/src/db/models.ts`.

Run `npm run dev` from `backend/`; `GET /api/health/supabase/database` checks PostgreSQL connectivity with `SELECT 1`. Candidate PII is not exposed through unauthenticated API routes. The publishable key is only for the separate Supabase REST check; never put a database password or secret/service-role key in frontend code.
