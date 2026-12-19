"""Add local backend authentication fields and refresh sessions.

Revision ID: 001_backend_core_auth
Revises: None
Create Date: 2026-12-05
"""

revision = "001_backend_core_auth"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from alembic import op

    op.execute("ALTER TABLE public.employees ADD COLUMN IF NOT EXISTS password_hash text")
    op.execute("ALTER TABLE public.employees ADD COLUMN IF NOT EXISTS last_login_at timestamptz")
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS public.auth_refresh_tokens (
          id uuid PRIMARY KEY,
          employee_id uuid NOT NULL REFERENCES public.employees(id) ON DELETE CASCADE,
          token_hash text NOT NULL UNIQUE,
          expires_at timestamptz NOT NULL,
          revoked_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS auth_refresh_tokens_employee_idx "
        "ON public.auth_refresh_tokens (employee_id, expires_at DESC)"
    )


def downgrade() -> None:
    from alembic import op

    op.execute("DROP TABLE IF EXISTS public.auth_refresh_tokens")
    op.execute("ALTER TABLE public.employees DROP COLUMN IF EXISTS password_hash")
    op.execute("ALTER TABLE public.employees DROP COLUMN IF EXISTS last_login_at")
