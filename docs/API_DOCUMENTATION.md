# API Documentation

The live OpenAPI document and Swagger UI are available at `/openapi.json` and
`/docs` when the local app is running on `http://127.0.0.1:8081`.

All router endpoints are scaffolding placeholders. They currently return HTTP
501 and do not authenticate users, access a database, or perform ATS business
operations. `/` and `/health` are available for basic application checks.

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
