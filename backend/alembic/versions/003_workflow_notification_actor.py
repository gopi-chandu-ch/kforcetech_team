"""Add notification actor and baseline history for existing approvals.

Revision ID: 003_workflow_notification_actor
Revises: 002_workflow_analytics
Create Date: 2026-12-05
"""

from alembic import op

revision = "003_workflow_notification_actor"
down_revision = "002_workflow_analytics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE public.notifications ADD COLUMN IF NOT EXISTS "
        "actor_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL"
    )
    op.execute(
        """
        INSERT INTO public.approval_history (
          id, approval_id, candidate_id, recruiter_id, reviewer_id, decision,
          reviewer_role, comments, decided_at, requisition_id, target_client, created_at
        )
        SELECT
          gen_random_uuid(),
          approval.id,
          approval.candidate_id,
          COALESCE(approval.requested_by_employee_id, candidate.submitted_by_employee_id),
          approval.reviewer_employee_id,
          CASE approval.status
            WHEN 'approved' THEN 'Approved'
            WHEN 'rejected' THEN 'Rejected'
            WHEN 'changes_requested' THEN 'Changes Requested'
            ELSE 'Pending Approval'
          END,
          CASE
            WHEN lower(reviewer.role) IN ('admin', 'hr admin', 'super admin', 'super_admin') THEN 'Super Admin'
            WHEN lower(reviewer.role) IN ('manager', 'hiring manager') THEN 'Delivery Manager'
            ELSE reviewer.role
          END,
          approval.comments,
          COALESCE(approval.decided_at, approval.created_at),
          COALESCE(candidate.metadata->>'requisition_id', candidate.metadata->>'requisitionId', candidate.metadata->>'requisition'),
          COALESCE(candidate.metadata->>'target_client', candidate.metadata->>'targetClient', candidate.metadata->>'client'),
          COALESCE(approval.decided_at, approval.created_at)
        FROM public.approvals AS approval
        JOIN public.candidates AS candidate ON candidate.id = approval.candidate_id
        LEFT JOIN public.employees AS reviewer ON reviewer.id = approval.reviewer_employee_id
        WHERE NOT EXISTS (
          SELECT 1
          FROM public.approval_history AS history
          WHERE history.approval_id = approval.id
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE public.notifications DROP COLUMN IF EXISTS actor_employee_id")
