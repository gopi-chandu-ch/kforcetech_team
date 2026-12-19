import { z } from 'zod'

const employeeFields = {
  full_name: z.string().trim().min(1).max(160),
  email: z.string().trim().email().max(254).transform(value => value.toLowerCase()),
  role: z.string().trim().min(2).max(64),
  is_active: z.boolean().optional(),
  auth_user_id: z.string().uuid().nullable().optional(),
  metadata: z.record(z.unknown()).optional()
}

export const createEmployeeSchema = z.object(employeeFields).strict()

export const updateEmployeeSchema = z.object({
  full_name: employeeFields.full_name.optional(),
  email: employeeFields.email.optional(),
  role: employeeFields.role.optional(),
  is_active: employeeFields.is_active,
  auth_user_id: employeeFields.auth_user_id,
  metadata: employeeFields.metadata
}).strict().refine(value => Object.keys(value).length > 0, {
  message: 'Provide at least one employee field to update.'
})

export const employeeListQuerySchema = z.object({
  q: z.string().trim().max(120).optional(),
  active: z.enum(['true', 'false']).optional()
})
