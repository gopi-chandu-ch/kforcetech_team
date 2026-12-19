export type CandidateStage = 'new' | 'review' | 'interview' | 'selected' | 'rejected'
export type InterviewStatus = 'scheduled' | 'completed' | 'cancelled'
export type ApprovalStatus = 'pending' | 'approved' | 'rejected'

export interface Employee {
  id: string
  auth_user_id: string | null
  full_name: string
  email: string
  role: string
  is_active: boolean
  created_at: string
  updated_at: string
  metadata: Record<string, unknown>
}

export interface Candidate {
  id: string
  first_name: string
  last_name: string
  email: string
  phone: string | null
  position: string
  stage: CandidateStage
  source: string | null
  submitted_by_employee_id: string | null
  created_at: string
  updated_at: string
  metadata: Record<string, unknown>
}

export interface Interview {
  id: string
  candidate_id: string
  interviewer_employee_id: string | null
  scheduled_at: string
  status: InterviewStatus
  outcome: string | null
  created_at: string
  updated_at: string
}

export interface Approval {
  id: string
  candidate_id: string
  requested_by_employee_id: string | null
  reviewer_employee_id: string | null
  status: ApprovalStatus
  decided_at: string | null
  created_at: string
  updated_at: string
}

export interface Notification {
  id: string
  recipient_employee_id: string
  candidate_id: string | null
  title: string
  body: string
  read_at: string | null
  created_at: string
}

export interface AuditLog {
  id: string
  actor_employee_id: string | null
  action: string
  entity_type: string
  entity_id: string | null
  metadata: Record<string, unknown>
  created_at: string
}
