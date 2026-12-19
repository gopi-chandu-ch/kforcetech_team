-- Additive auth fields for local JWT auth (non-destructive)
ALTER TABLE public.employees
  ADD COLUMN IF NOT EXISTS password_hash text,
  ADD COLUMN IF NOT EXISTS last_login_at timestamptz;

-- Ensure role values are normalized going forward via app logic; keep existing data.
CREATE INDEX IF NOT EXISTS employees_role_idx ON public.employees (lower(role));

-- Refresh tokens / sessions (revocable)
CREATE TABLE IF NOT EXISTS public.auth_refresh_tokens (
  id uuid PRIMARY KEY,
  employee_id uuid NOT NULL REFERENCES public.employees(id) ON DELETE CASCADE,
  token_hash text NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS auth_refresh_tokens_employee_idx ON public.auth_refresh_tokens (employee_id, expires_at DESC);

-- Candidate resume/document metadata
CREATE TABLE IF NOT EXISTS public.candidate_documents (
  id uuid PRIMARY KEY,
  candidate_id uuid NOT NULL REFERENCES public.candidates(id) ON DELETE CASCADE,
  uploaded_by_employee_id uuid REFERENCES public.employees(id) ON DELETE SET NULL,
  document_type text NOT NULL DEFAULT 'resume',
  original_name text NOT NULL,
  stored_name text NOT NULL,
  content_type text,
  size_bytes bigint NOT NULL,
  storage_path text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS candidate_documents_candidate_idx ON public.candidate_documents (candidate_id, created_at DESC);

-- Approval comments / history support
ALTER TABLE public.approvals
  ADD COLUMN IF NOT EXISTS comments text,
  ADD COLUMN IF NOT EXISTS decision_notes text;

-- Interview fields
ALTER TABLE public.interviews
  ADD COLUMN IF NOT EXISTS interview_type text,
  ADD COLUMN IF NOT EXISTS location text,
  ADD COLUMN IF NOT EXISTS notes text,
  ADD COLUMN IF NOT EXISTS feedback text;

-- Notifications read flag convenience
ALTER TABLE public.notifications
  ADD COLUMN IF NOT EXISTS is_read boolean NOT NULL DEFAULT false;
UPDATE public.notifications SET is_read = true WHERE read_at IS NOT NULL AND is_read = false;

-- Audit logs - ensure metadata column exists (it does) and add ip/user_agent optionally
ALTER TABLE public.audit_logs
  ADD COLUMN IF NOT EXISTS ip_address text,
  ADD COLUMN IF NOT EXISTS user_agent text;
