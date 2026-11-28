# API Documentation

The live OpenAPI document and Swagger UI are available at `/openapi.json` and
`/docs` when the local app is running on `http://127.0.0.1:8081`.

Most router endpoints remain scaffolding placeholders and return HTTP 501.
Candidate and recruitment pipeline endpoints persist data in the configured
database. `/` and `/health` are available for basic application checks.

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

## Candidates and pipeline

Candidates are available under `/candidates` (and the undocumented legacy
`/leads` alias). Candidate email addresses are unique and normalized to
lowercase. The application uses local SQLite (`./kforcetech.db`) unless
`DATABASE_URL` is configured.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/candidates/` | Create candidate |
| `GET` | `/candidates/` | List candidates; filters: `status`, `stage`, `recruiter_id`, `offset`, `limit` |
| `GET` | `/candidates/search?q=...` | Search name, email, or phone |
| `GET` | `/candidates/{candidate_id}` | Get candidate |
| `PUT` | `/candidates/{candidate_id}` | Update candidate details |
| `DELETE` | `/candidates/{candidate_id}` | Delete candidate and pipeline history |
| `PATCH` | `/candidates/{candidate_id}/status` | Update candidate status |
| `PATCH` | `/candidates/{candidate_id}/assign` | Assign or unassign a recruiter using `recruiter_id` |
| `GET` | `/pipeline/stages` | List available recruitment stages |
| `GET` | `/pipeline/` | List pipeline candidates; filters: `stage`, `recruiter_id`, `offset`, `limit` |
| `GET` | `/pipeline/search` | Search pipeline by candidate `q`, `stage`, or `recruiter_id` |
| `GET` | `/pipeline/{candidate_id}` | Get candidate's current pipeline record |
| `PATCH` | `/pipeline/{candidate_id}/stage` | Move candidate to another stage |
| `GET` | `/pipeline/{candidate_id}/history` | Read stage movement history |

Statuses: `new`, `active`, `on_hold`, `hired`, `rejected`. Pipeline stages:
`sourcing`, `screening`, `interview`, `offer`, `hired`, `rejected`. Creating a
candidate starts them in `sourcing` and records the initial history entry.
Authentication and recruiter directory validation are not implemented yet.
