ALTER TABLE public.employees
  ADD COLUMN IF NOT EXISTS auth_user_id uuid
  REFERENCES auth.users(id) ON DELETE SET NULL;

CREATE UNIQUE INDEX IF NOT EXISTS employees_auth_user_id_unique
  ON public.employees (auth_user_id)
  WHERE auth_user_id IS NOT NULL;

CREATE OR REPLACE FUNCTION app_private.is_employee_admin()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ''
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.employees AS employee
    WHERE employee.auth_user_id = auth.uid()
      AND employee.is_active
      AND lower(employee.role) IN ('admin', 'hr admin', 'super admin')
  );
$$;

REVOKE ALL ON FUNCTION app_private.is_employee_admin() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app_private.is_employee_admin() TO authenticated;
GRANT SELECT, INSERT, UPDATE ON public.employees TO authenticated;

DROP POLICY IF EXISTS employees_admin_select ON public.employees;
CREATE POLICY employees_admin_select
  ON public.employees
  FOR SELECT
  TO authenticated
  USING (app_private.is_employee_admin());

DROP POLICY IF EXISTS employees_admin_insert ON public.employees;
CREATE POLICY employees_admin_insert
  ON public.employees
  FOR INSERT
  TO authenticated
  WITH CHECK (app_private.is_employee_admin());

DROP POLICY IF EXISTS employees_admin_update ON public.employees;
CREATE POLICY employees_admin_update
  ON public.employees
  FOR UPDATE
  TO authenticated
  USING (app_private.is_employee_admin())
  WITH CHECK (app_private.is_employee_admin());
