CREATE TABLE public.candidate_import_approvals (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    requester_employee_id uuid NOT NULL
        REFERENCES public.employees(id),
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),
    filename text NOT NULL,
    candidate_count integer NOT NULL CHECK (candidate_count > 0),
    candidate_data jsonb NOT NULL
        CHECK (
            jsonb_typeof(candidate_data) = 'array'
            AND jsonb_array_length(candidate_data) = candidate_count
        ),
    reviewer_employee_id uuid REFERENCES public.employees(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    reviewed_at timestamptz,
    rejection_reason text,
    CONSTRAINT candidate_import_approvals_review_state CHECK (
        (status = 'pending'
            AND reviewer_employee_id IS NULL
            AND reviewed_at IS NULL
            AND rejection_reason IS NULL)
        OR
        (status = 'approved'
            AND reviewer_employee_id IS NOT NULL
            AND reviewed_at IS NOT NULL
            AND rejection_reason IS NULL)
        OR
        (status = 'rejected'
            AND reviewer_employee_id IS NOT NULL
            AND reviewed_at IS NOT NULL
            AND rejection_reason IS NOT NULL)
    )
);

CREATE INDEX candidate_import_approvals_requester_created_idx
    ON public.candidate_import_approvals
    (requester_employee_id, created_at DESC);

CREATE INDEX candidate_import_approvals_status_created_idx
    ON public.candidate_import_approvals (status, created_at DESC);

ALTER TABLE public.candidate_import_approvals ENABLE ROW LEVEL SECURITY;
