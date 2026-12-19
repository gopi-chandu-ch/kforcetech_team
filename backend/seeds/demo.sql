INSERT INTO public.employees (id, full_name, email, role)
VALUES
  ('a4000000-0000-4000-8000-000000000001', 'Jordan Lee', 'jordan.lee@kforcetech.example', 'Recruiter'),
  ('a4000000-0000-4000-8000-000000000002', 'Morgan Patel', 'morgan.patel@kforcetech.example', 'Hiring Manager')
ON CONFLICT DO NOTHING;

INSERT INTO public.candidates
  (id, first_name, last_name, email, phone, position, stage, source, submitted_by_employee_id)
VALUES
  ('a4000000-0000-4000-8000-000000000101', 'Avery', 'Chen', 'avery.chen@example.com', '+1-202-555-0141', 'Senior Backend Engineer', 'interview', 'Employee referral', 'a4000000-0000-4000-8000-000000000001'),
  ('a4000000-0000-4000-8000-000000000102', 'Samira', 'Khan', 'samira.khan@example.com', '+1-202-555-0142', 'Product Designer', 'review', 'Careers page', 'a4000000-0000-4000-8000-000000000001'),
  ('a4000000-0000-4000-8000-000000000103', 'Noah', 'Rivera', 'noah.rivera@example.com', '+1-202-555-0143', 'Data Analyst', 'new', 'Employee referral', 'a4000000-0000-4000-8000-000000000001')
ON CONFLICT DO NOTHING;

INSERT INTO public.interviews
  (id, candidate_id, interviewer_employee_id, scheduled_at, status)
VALUES
  ('a4000000-0000-4000-8000-000000000201', 'a4000000-0000-4000-8000-000000000101', 'a4000000-0000-4000-8000-000000000002', now() + interval '2 days', 'scheduled'),
  ('a4000000-0000-4000-8000-000000000202', 'a4000000-0000-4000-8000-000000000102', 'a4000000-0000-4000-8000-000000000002', now() + interval '5 days', 'scheduled')
ON CONFLICT DO NOTHING;

INSERT INTO public.approvals
  (id, candidate_id, requested_by_employee_id, reviewer_employee_id, status)
VALUES
  ('a4000000-0000-4000-8000-000000000301', 'a4000000-0000-4000-8000-000000000101', 'a4000000-0000-4000-8000-000000000001', 'a4000000-0000-4000-8000-000000000002', 'pending')
ON CONFLICT DO NOTHING;

INSERT INTO public.notifications (id, recipient_employee_id, candidate_id, title, body)
VALUES
  ('a4000000-0000-4000-8000-000000000401', 'a4000000-0000-4000-8000-000000000002', 'a4000000-0000-4000-8000-000000000101', 'Interview scheduled', 'An interview is scheduled for Avery Chen.'),
  ('a4000000-0000-4000-8000-000000000402', 'a4000000-0000-4000-8000-000000000001', 'a4000000-0000-4000-8000-000000000102', 'Candidate ready for review', 'Samira Khan is ready for application review.')
ON CONFLICT DO NOTHING;

INSERT INTO public.audit_logs (id, actor_employee_id, action, entity_type, entity_id, metadata)
VALUES
  ('a4000000-0000-4000-8000-000000000501', 'a4000000-0000-4000-8000-000000000001', 'candidate_created', 'candidate', 'a4000000-0000-4000-8000-000000000101', '{"source":"demo seed"}'::jsonb)
ON CONFLICT DO NOTHING;
