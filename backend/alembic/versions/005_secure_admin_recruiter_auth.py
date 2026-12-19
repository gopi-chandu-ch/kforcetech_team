"""Use ADMIN and RECRUITER accounts with login and token security fields.

Revision ID: 005_secure_admin_recruiter_auth
Revises: 004_candidate_management
"""

from alembic import op

revision = "005_secure_admin_recruiter_auth"
down_revision = "004_candidate_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE public.employees
          ADD COLUMN IF NOT EXISTS username text,
          ADD COLUMN IF NOT EXISTS phone text,
          ADD COLUMN IF NOT EXISTS must_change_password boolean NOT NULL DEFAULT false,
          ADD COLUMN IF NOT EXISTS token_version integer NOT NULL DEFAULT 0
        """
    )
    op.execute(
        """
        UPDATE public.employees
        SET username =
          COALESCE(
            NULLIF(
              left(regexp_replace(lower(split_part(email, '@', 1)), '[^a-z0-9._-]', '', 'g'), 48),
              ''
            ),
            'user'
          )
          || '-'
          || left(replace(id::text, '-', ''), 12),
          phone = COALESCE(phone, metadata->>'phone')
        WHERE username IS NULL OR btrim(username) = ''
        """
    )
    op.execute(
        """
        UPDATE public.employees
        SET role = CASE
          WHEN lower(btrim(role)) = 'recruiter' THEN 'RECRUITER'
          ELSE 'ADMIN'
        END
        """
    )
    op.execute(
        "ALTER TABLE public.employees ALTER COLUMN username SET NOT NULL"
    )
    op.execute(
        "ALTER TABLE public.employees DROP CONSTRAINT IF EXISTS employees_role_check"
    )
    op.execute(
        """
        ALTER TABLE public.employees
        ADD CONSTRAINT employees_role_check CHECK (role IN ('ADMIN', 'RECRUITER'))
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS employees_username_lower_uq "
        "ON public.employees (lower(username))"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS employees_email_lower_uq "
        "ON public.employees (lower(email))"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS public.auth_login_attempts (
          identity_key varchar(64) PRIMARY KEY,
          failure_count integer NOT NULL DEFAULT 0,
          window_started_at timestamptz NOT NULL,
          locked_until timestamptz,
          updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS auth_login_attempts_locked_idx "
        "ON public.auth_login_attempts (locked_until) WHERE locked_until IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS public.auth_login_attempts")
    op.execute("DROP INDEX IF EXISTS public.employees_email_lower_uq")
    op.execute("DROP INDEX IF EXISTS public.employees_username_lower_uq")
    op.execute("ALTER TABLE public.employees DROP CONSTRAINT IF EXISTS employees_role_check")
    op.execute(
        """
        UPDATE public.employees
        SET role = CASE WHEN role = 'RECRUITER' THEN 'recruiter' ELSE 'super_admin' END
        """
    )
    op.execute("ALTER TABLE public.employees ALTER COLUMN username DROP NOT NULL")
    op.execute(
        """
        ALTER TABLE public.employees
          DROP COLUMN IF EXISTS token_version,
          DROP COLUMN IF EXISTS must_change_password,
          DROP COLUMN IF EXISTS phone,
          DROP COLUMN IF EXISTS username
        """
    )
