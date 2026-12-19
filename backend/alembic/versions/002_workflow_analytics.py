"""Add immutable approval history for ATS workflow.

Revision ID: 002_workflow_analytics
Revises: 001_backend_core_auth
Create Date: 2026-12-05
"""

from alembic import op

revision = "002_workflow_analytics"
down_revision = "001_backend_core_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE public.notifications ADD COLUMN IF NOT EXISTS "
        "notification_type text NOT NULL DEFAULT 'system'"
    )
    op.execute("ALTER TABLE public.approvals DROP CONSTRAINT IF EXISTS approvals_status_check")
    op.execute(
        """
        ALTER TABLE public.approvals
        ADD CONSTRAINT approvals_status_check
        CHECK (status IN ('pending', 'approved', 'rejected', 'changes_requested'))
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS public.approval_history (
          id uuid PRIMARY KEY,
          approval_id uuid NOT NULL REFERENCES public.approvals(id) ON DELETE CASCADE,
          candidate_id uuid NOT NULL REFERENCES public.candidates(id) ON DELETE CASCADE,
          recruiter_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
          reviewer_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
          decision text NOT NULL CHECK (
            decision IN ('Pending Approval', 'Approved', 'Rejected', 'Changes Requested')
          ),
          reviewer_role text,
          comments text,
          decided_at timestamptz NOT NULL DEFAULT now(),
          requisition_id text,
          target_client text,
          created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS approval_history_candidate_time_idx "
        "ON public.approval_history (candidate_id, decided_at DESC)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS approval_history_reviewer_time_idx "
        "ON public.approval_history (reviewer_id, decided_at DESC)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS public.approval_history")
    op.execute("ALTER TABLE public.notifications DROP COLUMN IF EXISTS notification_type")
    op.execute("ALTER TABLE public.approvals DROP CONSTRAINT IF EXISTS approvals_status_check")
    op.execute(
        """
        ALTER TABLE public.approvals
        ADD CONSTRAINT approvals_status_check
        CHECK (status IN ('pending', 'approved', 'rejected'))
        """
    )
