CREATE TABLE IF NOT EXISTS public.employees (
  id uuid PRIMARY KEY,
  full_name text NOT NULL,
  email text NOT NULL,
  role text NOT NULL,
  is_active boolean NOT NULL DEFAULT true,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS employees_email_lower_unique
  ON public.employees (lower(email));

CREATE TABLE IF NOT EXISTS public.candidates (
  id uuid PRIMARY KEY,
  first_name text NOT NULL,
  last_name text NOT NULL,
  email text NOT NULL,
  phone text,
  position text NOT NULL,
  stage text NOT NULL DEFAULT 'new'
    CHECK (stage IN ('new', 'review', 'interview', 'selected', 'rejected')),
  source text,
  submitted_by_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS candidates_stage_created_at_idx
  ON public.candidates (stage, created_at DESC);
CREATE INDEX IF NOT EXISTS candidates_submitted_by_employee_id_idx
  ON public.candidates (submitted_by_employee_id);
CREATE INDEX IF NOT EXISTS candidates_email_lower_idx
  ON public.candidates (lower(email));

CREATE TABLE IF NOT EXISTS public.interviews (
  id uuid PRIMARY KEY,
  candidate_id uuid NOT NULL REFERENCES public.candidates(id) ON DELETE CASCADE,
  interviewer_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
  scheduled_at timestamptz NOT NULL,
  status text NOT NULL DEFAULT 'scheduled'
    CHECK (status IN ('scheduled', 'completed', 'cancelled')),
  outcome text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS interviews_candidate_scheduled_idx
  ON public.interviews (candidate_id, scheduled_at);
CREATE INDEX IF NOT EXISTS interviews_interviewer_scheduled_idx
  ON public.interviews (interviewer_employee_id, scheduled_at);

CREATE TABLE IF NOT EXISTS public.approvals (
  id uuid PRIMARY KEY,
  candidate_id uuid NOT NULL REFERENCES public.candidates(id) ON DELETE CASCADE,
  requested_by_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
  reviewer_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
  status text NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending', 'approved', 'rejected')),
  decided_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS approvals_status_created_at_idx
  ON public.approvals (status, created_at DESC);
CREATE INDEX IF NOT EXISTS approvals_candidate_id_idx
  ON public.approvals (candidate_id);

CREATE TABLE IF NOT EXISTS public.notifications (
  id uuid PRIMARY KEY,
  recipient_employee_id uuid NOT NULL REFERENCES public.employees(id) ON DELETE CASCADE,
  candidate_id uuid REFERENCES public.candidates(id) ON DELETE SET NULL,
  title text NOT NULL,
  body text NOT NULL,
  read_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS notifications_recipient_created_at_idx
  ON public.notifications (recipient_employee_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.audit_logs (
  id uuid PRIMARY KEY,
  actor_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
  action text NOT NULL,
  entity_type text NOT NULL,
  entity_id uuid,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS audit_logs_entity_created_at_idx
  ON public.audit_logs (entity_type, entity_id, created_at DESC);

ALTER TABLE public.employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.interviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
