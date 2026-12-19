import { Router } from 'express'
import { z, ZodError } from 'zod'
import { requireEmployeeAdmin } from '../middleware/requireEmployeeAdmin.js'
import {
  createEmployeeSchema,
  employeeListQuerySchema,
  updateEmployeeSchema
} from '../schemas/employee.js'
import { EmployeeService } from '../services/employeeService.js'

const router = Router()
const employees = new EmployeeService()
const employeeIdSchema = z.string().uuid()

router.use(requireEmployeeAdmin)

router.get('/', async (req, res) => {
  const query = employeeListQuerySchema.safeParse(req.query)
  if (!query.success) {
    return res.status(400).json({ error: 'Invalid employee filters.', details: query.error.flatten() })
  }

  try {
    const records = await employees.list({
      q: query.data.q,
      active: query.data.active === undefined ? undefined : query.data.active === 'true'
    })
    return res.json({ employees: records })
  } catch (error) {
    return respondWithDatabaseError(res, error)
  }
})

router.get('/:id', async (req, res) => {
  const id = employeeIdSchema.safeParse(req.params.id)
  if (!id.success) return res.status(400).json({ error: 'Invalid employee ID.' })
  try {
    const employee = await employees.getById(id.data)
    if (!employee) return res.status(404).json({ error: 'Employee not found.' })
    return res.json({ employee })
  } catch (error) {
    return respondWithDatabaseError(res, error)
  }
})

router.post('/', async (req, res) => {
  const body = createEmployeeSchema.safeParse(req.body)
  if (!body.success) return respondWithValidationError(res, body.error)

  try {
    const employee = await employees.create(body.data)
    return res.status(201).json({ employee })
  } catch (error) {
    return respondWithDatabaseError(res, error)
  }
})

router.patch('/:id', async (req, res) => {
  const id = employeeIdSchema.safeParse(req.params.id)
  if (!id.success) return res.status(400).json({ error: 'Invalid employee ID.' })
  const body = updateEmployeeSchema.safeParse(req.body)
  if (!body.success) return respondWithValidationError(res, body.error)

  try {
    const employee = await employees.update(id.data, body.data)
    if (!employee) return res.status(404).json({ error: 'Employee not found.' })
    return res.json({ employee })
  } catch (error) {
    return respondWithDatabaseError(res, error)
  }
})

function respondWithValidationError(res: import('express').Response, error: ZodError) {
  return res.status(400).json({ error: 'Invalid employee data.', details: error.flatten() })
}

function respondWithDatabaseError(res: import('express').Response, error: unknown) {
  const code = error instanceof Error && 'code' in error ? String(error.code) : 'UNKNOWN'
  if (code === '23505') {
    return res.status(409).json({ error: 'That email or Supabase Auth user is already assigned to an employee.' })
  }
  if (code === '23503') {
    return res.status(400).json({ error: 'The linked Supabase Auth user does not exist.' })
  }
  console.error(`Employee database operation failed (${code}).`)
  return res.status(500).json({ error: 'Employee operation failed.' })
}

export default router
