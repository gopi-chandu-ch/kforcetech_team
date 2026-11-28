# Development Guidelines

## Branch and assignment

1. Agree on a router assignment and update `ROUTER_ASSIGNMENTS.md`.
2. Create the corresponding feature branch, such as
   `git switch -c feature/employees`.
3. Keep the change scoped to the assigned router and its required schemas,
   services, models, and tests.

## Implementation workflow

- Define request and response models in `schemas/`; validate inputs at the API
  boundary and avoid returning database models directly.
- Put business logic in `services/`, not in router functions.
- Put SQLAlchemy 2.x models in `models/`, derive them from
  `database.base.Base`, and avoid importing routers from models.
- Obtain database sessions through `database.connection.get_db`. Configure
  PostgreSQL only via an untracked `.env`; do not connect to it until agreed.
- Add authentication and role dependencies from `core/` only after the
  authentication implementation has been reviewed. The current security and
  permissions modules are placeholders, not production controls.
- Add focused endpoint tests for success, validation, authorization, and error
  cases. Keep tests independent of a developer's local PostgreSQL instance
  where practical.
- Replace endpoint 501 responses only when the implementation and tests are
  ready. Do not mix unrelated router work into the branch.

## Pull requests and integration

1. Run the tests and relevant lint/type checks locally.
2. Review the diff, update API documentation and assignment status, then push
   the feature branch.
3. Open a pull request describing behavior, tests, migration needs, and any
   configuration changes. Request review from the team before merging.
4. To resolve conflicts, fetch the target branch, merge or rebase it into the
   feature branch, resolve conflicts deliberately, rerun tests, and push the
   updated feature branch. Do not force-push shared branches without team
   agreement.

## Schema and migration coordination

Coordinate model and migration changes when multiple features share entities.
Generate Alembic revisions only after database metadata is configured; review
the generated migration before applying it. Never include real credentials or
local `.env` files in a commit.
