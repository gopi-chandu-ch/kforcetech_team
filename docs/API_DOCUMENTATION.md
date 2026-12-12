# API Documentation

The live OpenAPI document and Swagger UI are available at `/openapi.json` and
`/docs` when the local app is running on `http://127.0.0.1:8081`.

Most router endpoints are scaffolding placeholders and return HTTP 501.
Supabase Auth implements employee login, logout, token refresh, and current
employee lookup. The import endpoints accept CSV and XLSX files up to 10 MB.
`POST /imports/upload` requires an authenticated ADMIN or RECRUITER and
validates/previews candidate rows without saving them. After reviewing the
preview, a RECRUITER uploads the file to `POST /imports/confirm` to revalidate
and submit the batch for approval. This returns HTTP 202; it does not save
candidates. An ADMIN reviews requests through `/approvals` and approves or
rejects them. Candidates are inserted atomically only after approval. `/` and
`/health` are available for basic application checks.

Employee accounts must already exist in Supabase Auth and be linked to an
active row in `public.employees` through `auth_user_id`. Self-registration and
password changes are not implemented.

`POST /auth/login` accepts `email` and `password`. Use the returned
`access_token` as a Bearer token for `/auth/me`, import endpoints, and
approval endpoints.
`POST /auth/refresh` accepts a `refresh_token`; `POST /auth/logout` accepts a
Bearer access token.

## Resume Extraction Preview

`POST /api/v1/resumes/extract` accepts an authenticated PDF or DOCX resume
(maximum 10 MB) and returns extracted fields for recruiter review. The preview
does not store the file or modify candidate records. Each field includes its
value, confidence, source text, section, and review status; missing values are
returned as `null`. Scanned PDFs are detected, but OCR is not configured.

The import endpoint rejects missing or blank headers, duplicate headers,
ambiguous aliases for the same candidate field, missing required columns,
malformed files, and rows with a different number of values than the header.
Candidate imports must include a Position value, which maps to the existing
candidate table's required `position` field. Candidate Name is split at the
first space into `first_name` and `last_name`; a single-word name has an empty
`last_name`. Email is stored lowercase, and phone, position, source
(`import`), and `submitted_by_employee_id` are stored in their corresponding
candidate columns. Technical skills, experience, company, location, visa, and
resume values are stored in the candidate `metadata` JSONB column. This
associates each candidate with its uploader; candidate read endpoints still
need to enforce the chosen visibility policy.

`POST /imports/confirm` is restricted to RECRUITER and requires the approval
table migration at
`database/migrations/001_create_candidate_import_approvals.sql`. It returns
the approval request ID and candidate count. Invalid rows return HTTP 422;
existing candidate emails return HTTP 409. Neither response creates a request.

`GET /approvals` lists requests visible to the caller; `GET /approvals/pending`
lists pending requests. Admins can see all requests; recruiters can see only
their own. `GET /approvals/{approval_id}` returns the request and its candidate
data to an admin or its requester. Only admins can call
`PATCH /approvals/{approval_id}/approve` or
`PATCH /approvals/{approval_id}/reject`. Approval inserts all candidates and
updates the request in one transaction. If an email has become a duplicate
since submission, approval returns HTTP 409 and inserts none. Rejection
requires a non-blank `reason` and does not create candidate records.

## Router prefixes

| Router | Prefix |
|---|---|
| Auth | `/auth` |
| Dashboard | `/dashboard` |
| Employees | `/employees` |
| Leads | `/leads` |
| Pipeline | `/pipeline` |
| Imports | `/imports` |
| Approvals | `/approvals` |
| Activity | `/activity` |
