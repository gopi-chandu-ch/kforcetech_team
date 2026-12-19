"""Add candidate profile, activity, and duplicate-review data.

Revision ID: 004_candidate_management
Revises: 003_workflow_notification_actor
"""

from alembic import op

revision = "004_candidate_management"
down_revision = "003_workflow_notification_actor"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE public.candidates
          ADD COLUMN IF NOT EXISTS recruiter_id uuid
            REFERENCES public.employees(id) ON DELETE SET NULL,
          ADD COLUMN IF NOT EXISTS current_location text,
          ADD COLUMN IF NOT EXISTS current_employer text,
          ADD COLUMN IF NOT EXISTS designation text,
          ADD COLUMN IF NOT EXISTS total_experience_years double precision,
          ADD COLUMN IF NOT EXISTS us_it_experience_years double precision,
          ADD COLUMN IF NOT EXISTS notice_period_days integer,
          ADD COLUMN IF NOT EXISTS primary_skills jsonb NOT NULL DEFAULT '[]'::jsonb,
          ADD COLUMN IF NOT EXISTS secondary_skills jsonb NOT NULL DEFAULT '[]'::jsonb,
          ADD COLUMN IF NOT EXISTS certifications jsonb NOT NULL DEFAULT '[]'::jsonb,
          ADD COLUMN IF NOT EXISTS work_auth_type text,
          ADD COLUMN IF NOT EXISTS h1b_status text,
          ADD COLUMN IF NOT EXISTS stamping_status text,
          ADD COLUMN IF NOT EXISTS h1b_validity_date date,
          ADD COLUMN IF NOT EXISTS stamping_consular_post text,
          ADD COLUMN IF NOT EXISTS i94_validity_date date,
          ADD COLUMN IF NOT EXISTS open_to_relocate boolean NOT NULL DEFAULT false,
          ADD COLUMN IF NOT EXISTS linked_in_url text,
          ADD COLUMN IF NOT EXISTS is_profile_verified boolean NOT NULL DEFAULT false,
          ADD COLUMN IF NOT EXISTS target_client text,
          ADD COLUMN IF NOT EXISTS requisition_id text,
          ADD COLUMN IF NOT EXISTS target_role text,
          ADD COLUMN IF NOT EXISTS expected_rate_usd_per_hour numeric(10, 2),
          ADD COLUMN IF NOT EXISTS recruiter_comments text,
          ADD COLUMN IF NOT EXISTS submission_date timestamptz,
          ADD COLUMN IF NOT EXISTS resume_filename text,
          ADD COLUMN IF NOT EXISTS resume_version text,
          ADD COLUMN IF NOT EXISTS archived_at timestamptz
        """
    )
    op.execute(
        """
        UPDATE public.candidates
        SET designation = COALESCE(designation, position),
            target_role = COALESCE(
              target_role,
              metadata->>'target_role',
              metadata->>'targetRole',
              position
            ),
            target_client = COALESCE(
              target_client,
              metadata->>'target_client',
              metadata->>'targetClient',
              metadata->>'client'
            ),
            requisition_id = COALESCE(
              requisition_id,
              metadata->>'requisition_id',
              metadata->>'requisitionId',
              metadata->>'requisition'
            ),
            linked_in_url = COALESCE(
              linked_in_url,
              metadata->>'linked_in_url',
              metadata->>'linkedInUrl'
            ),
            recruiter_comments = COALESCE(
              recruiter_comments,
              metadata->>'recruiter_comments',
              metadata->>'recruiterComments'
            )
        """
    )
    op.execute(
        """
        UPDATE public.candidates AS candidate
        SET recruiter_id = candidate.submitted_by_employee_id
        FROM public.employees AS employee
        WHERE candidate.recruiter_id IS NULL
          AND employee.id = candidate.submitted_by_employee_id
          AND lower(employee.role) = 'recruiter'
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS candidates_recruiter_id_idx "
        "ON public.candidates (recruiter_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS candidates_linked_in_url_idx "
        "ON public.candidates (lower(linked_in_url)) WHERE linked_in_url IS NOT NULL"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS candidates_active_created_idx "
        "ON public.candidates (created_at DESC) WHERE archived_at IS NULL"
    )
    op.execute(
        """
        ALTER TABLE public.candidate_documents
          ADD COLUMN IF NOT EXISTS version text
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS public.candidate_activities (
          id uuid PRIMARY KEY,
          candidate_id uuid NOT NULL REFERENCES public.candidates(id) ON DELETE CASCADE,
          actor_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
          action text NOT NULL,
          details jsonb NOT NULL DEFAULT '{}'::jsonb,
          created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS candidate_activities_timeline_idx "
        "ON public.candidate_activities (candidate_id, created_at DESC)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS public.candidate_duplicate_matches (
          id uuid PRIMARY KEY,
          primary_candidate_id uuid NOT NULL,
          duplicate_candidate_id uuid NOT NULL,
          duplicate_field text NOT NULL CHECK (
            duplicate_field IN ('email', 'phone', 'linked_in_url')
          ),
          matched_value text NOT NULL,
          status text NOT NULL DEFAULT 'pending_review' CHECK (
            status IN ('pending_review', 'resolved_merged', 'resolved_dismissed')
          ),
          detected_by_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
          resolved_by_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
          resolution_note text,
          detected_at timestamptz NOT NULL DEFAULT now(),
          resolved_at timestamptz
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS candidate_duplicate_status_time_idx "
        "ON public.candidate_duplicate_matches (status, detected_at DESC)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS public.candidate_duplicate_matches")
    op.execute("DROP TABLE IF EXISTS public.candidate_activities")
    op.execute("ALTER TABLE public.candidate_documents DROP COLUMN IF EXISTS version")
    op.execute("DROP INDEX IF EXISTS public.candidates_active_created_idx")
    op.execute("DROP INDEX IF EXISTS public.candidates_linked_in_url_idx")
    op.execute("DROP INDEX IF EXISTS public.candidates_recruiter_id_idx")
    op.execute(
        """
        ALTER TABLE public.candidates
          DROP COLUMN IF EXISTS recruiter_id,
          DROP COLUMN IF EXISTS current_location,
          DROP COLUMN IF EXISTS current_employer,
          DROP COLUMN IF EXISTS designation,
          DROP COLUMN IF EXISTS total_experience_years,
          DROP COLUMN IF EXISTS us_it_experience_years,
          DROP COLUMN IF EXISTS notice_period_days,
          DROP COLUMN IF EXISTS primary_skills,
          DROP COLUMN IF EXISTS secondary_skills,
          DROP COLUMN IF EXISTS certifications,
          DROP COLUMN IF EXISTS work_auth_type,
          DROP COLUMN IF EXISTS h1b_status,
          DROP COLUMN IF EXISTS stamping_status,
          DROP COLUMN IF EXISTS h1b_validity_date,
          DROP COLUMN IF EXISTS stamping_consular_post,
          DROP COLUMN IF EXISTS i94_validity_date,
          DROP COLUMN IF EXISTS open_to_relocate,
          DROP COLUMN IF EXISTS linked_in_url,
          DROP COLUMN IF EXISTS is_profile_verified,
          DROP COLUMN IF EXISTS target_client,
          DROP COLUMN IF EXISTS requisition_id,
          DROP COLUMN IF EXISTS target_role,
          DROP COLUMN IF EXISTS expected_rate_usd_per_hour,
          DROP COLUMN IF EXISTS recruiter_comments,
          DROP COLUMN IF EXISTS submission_date,
          DROP COLUMN IF EXISTS resume_filename,
          DROP COLUMN IF EXISTS resume_version,
          DROP COLUMN IF EXISTS archived_at
        """
    )
