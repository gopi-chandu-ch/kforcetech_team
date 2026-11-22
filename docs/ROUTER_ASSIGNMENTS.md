# Router Assignments

Assignments are intentionally unclaimed. Update this document as work is
assigned and tested.

| Router | Purpose | Endpoints | Developer | Status | Dependencies | Tests |
|---|---|---|---|---|---|---|
| auth | Account and token lifecycle | `POST /register`, `POST /login`, `POST /logout`, `GET /me`, `POST /refresh`, `POST /change-password` | TBD | Scaffolded | User model, schemas, security | Not started |
| dashboard | ATS summary and activity | `GET /overview`, `GET /quick-stats`, `GET /recent-activity` | TBD | Scaffolded | Leads, employees, pipeline, activity | Not started |
| employees | Employee management | `POST /`, `GET /`, `GET /{employee_id}`, `PUT /{employee_id}`, `DELETE /{employee_id}`, `GET /search` | TBD | Scaffolded | Employee model, schemas, permissions | Not started |
| leads | Candidate lead management | `POST /`, `GET /`, `GET /{lead_id}`, `PUT /{lead_id}`, `DELETE /{lead_id}`, `GET /search`, `PATCH /{lead_id}/status`, `PATCH /{lead_id}/assign` | TBD | Scaffolded | Lead model, employee model, permissions | Not started |
| pipeline | Candidate recruitment stages | `POST /`, `GET /`, `GET /{pipeline_id}`, `PUT /{pipeline_id}`, `DELETE /{pipeline_id}`, `PATCH /{pipeline_id}/stage`, `GET /search` | TBD | Scaffolded | Pipeline and lead models, permissions | Not started |
| imports | Candidate spreadsheet import | `POST /upload`, `POST /preview`, `POST /paste`, `POST /validate`, `GET /history` | TBD | Scaffolded | Import service, file validation, lead model | Not started |
| approvals | Approval request workflow | `POST /`, `GET /`, `GET /{approval_id}`, `PATCH /{approval_id}/approve`, `PATCH /{approval_id}/reject`, `GET /pending` | TBD | Scaffolded | Approval model, user model, permissions | Not started |
| activity | Audit/activity logs | `GET /`, `GET /{activity_id}`, `GET /user/{user_id}` | TBD | Scaffolded | Activity model, user model, permissions | Not started |

Suggested feature branches: `feature/auth`, `feature/employees`,
`feature/leads`, `feature/pipeline`, `feature/imports`, `feature/approvals`,
`feature/dashboard`, and `feature/activity`.
