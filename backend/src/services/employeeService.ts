import { randomUUID } from 'node:crypto'
import type { Employee } from '../db/models.js'
import { getDatabasePool } from '../db/pool.js'

const employeeColumns = `
  id,
  auth_user_id,
  full_name,
  email,
  role,
  is_active,
  metadata,
  created_at,
  updated_at
`

export interface EmployeeInput {
  full_name: string
  email: string
  role: string
  is_active?: boolean
  auth_user_id?: string | null
  metadata?: Record<string, unknown>
}

export interface EmployeeFilters {
  q?: string
  active?: boolean
}

export class EmployeeService {
  async list(filters: EmployeeFilters = {}): Promise<Employee[]> {
    const values: unknown[] = []
    const conditions: string[] = []

    if (filters.active !== undefined) {
      values.push(filters.active)
      conditions.push(`is_active = $${values.length}`)
    }
    if (filters.q) {
      values.push(`%${filters.q}%`)
      conditions.push(`(full_name ILIKE $${values.length} OR email ILIKE $${values.length} OR role ILIKE $${values.length})`)
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : ''
    const result = await getDatabasePool().query<Employee>(
      `SELECT ${employeeColumns} FROM public.employees ${where} ORDER BY lower(full_name), id`,
      values
    )
    return result.rows
  }

  async getById(id: string): Promise<Employee | null> {
    const result = await getDatabasePool().query<Employee>(
      `SELECT ${employeeColumns} FROM public.employees WHERE id = $1`,
      [id]
    )
    return result.rows[0] ?? null
  }

  async create(input: EmployeeInput): Promise<Employee> {
    const result = await getDatabasePool().query<Employee>(
      `INSERT INTO public.employees
        (id, auth_user_id, full_name, email, role, is_active, metadata)
       VALUES ($1, $2, $3, $4, $5, $6, $7)
       RETURNING ${employeeColumns}`,
      [
        randomUUID(),
        input.auth_user_id ?? null,
        input.full_name,
        input.email,
        input.role,
        input.is_active ?? true,
        input.metadata ?? {}
      ]
    )
    return result.rows[0]
  }

  async update(id: string, input: Partial<EmployeeInput>): Promise<Employee | null> {
    const values: unknown[] = []
    const assignments: string[] = []
    const fields: Array<keyof EmployeeInput> = [
      'full_name', 'email', 'role', 'is_active', 'auth_user_id', 'metadata'
    ]

    for (const field of fields) {
      if (Object.hasOwn(input, field)) {
        values.push(input[field])
        assignments.push(`${field} = $${values.length}`)
      }
    }
    assignments.push('updated_at = now()')
    values.push(id)

    const result = await getDatabasePool().query<Employee>(
      `UPDATE public.employees
       SET ${assignments.join(', ')}
       WHERE id = $${values.length}
       RETURNING ${employeeColumns}`,
      values
    )
    return result.rows[0] ?? null
  }
}
