# Router Assignments

Assignments are intentionally unclaimed. Update this document as work is
assigned and tested.

| Router | Purpose | Endpoints | Developer | Status | Dependencies | Tests |
|---|---|---|---|---|---|---|
| auth | Account and token lifecycle | `POST /register`, `POST /login`, `POST /logout`, `GET /me`, `POST /refresh`, `POST /change-password` | TBD | Scaffolded | User model, schemas, security | Not started |
| dashboard | ATS summary and activity | `GET /overview`, `GET /quick-stats`, `GET /recent-activity` | TBD | Scaffolded | Leads, employees, pipeline, activity | Not started |
| employees | Employee management | `POST /`, `GET /`, `GET /{employee_id}`, `PUT /{employee_id}`, `DELETE /{employee_id}`, `GET /search` | TBD | Scaffolded | Employee model, schemas, permissions | Not started |
| leads / candidates | Candidate CRUD, search, recruiter assignment, and status | `POST /`, `GET /`, `GET /search`, `GET /{candidate_id}`, `PUT /{candidate_id}`, `DELETE /{candidate_id}`, `PATCH /{candidate_id}/status`, `PATCH /{candidate_id}/assign` | TBD | Implemented | Candidate model and database | Focused service tests |
| pipeline | Candidate recruitment stages and movement history | `GET /stages`, `GET /`, `GET /search`, `GET /{candidate_id}`, `PATCH /{candidate_id}/stage`, `GET /{candidate_id}/history` | TBD | Implemented | Candidate and pipeline history models | Focused service tests |
| imports | Candidate spreadsheet import | `POST /upload`, `POST /preview`, `POST /paste`, `POST /validate`, `GET /history` | TBD | Scaffolded | Import service, file validation, lead model | Not started |
| approvals | Approval request workflow | `POST /`, `GET /`, `GET /{approval_id}`, `PATCH /{approval_id}/approve`, `PATCH /{approval_id}/reject`, `GET /pending` | TBD | Scaffolded | Approval model, user model, permissions | Not started |
| activity | Audit/activity logs | `GET /`, `GET /{activity_id}`, `GET /user/{user_id}` | TBD | Scaffolded | Activity model, user model, permissions | Not started |

Suggested feature branches: `feature/auth`, `feature/employees`,
`feature/leads`, `feature/pipeline`, `feature/imports`, `feature/approvals`,
`feature/dashboard`, and `feature/activity`.
