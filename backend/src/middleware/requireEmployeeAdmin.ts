import { createClient } from '@supabase/supabase-js'
import type { NextFunction, Request, Response } from 'express'
import { config } from '../config.js'
import { getDatabasePool } from '../db/pool.js'

const authClient = config.supabaseUrl && config.supabasePublishableKey
  ? createClient(config.supabaseUrl, config.supabasePublishableKey, {
      auth: { autoRefreshToken: false, persistSession: false }
    })
  : undefined

export async function requireEmployeeAdmin(
  req: Request,
  res: Response,
  next: NextFunction
) {
  if (!authClient) {
    return res.status(503).json({ error: 'Supabase Auth is not configured on the backend.' })
  }

  const authorization = req.header('authorization')
  const match = authorization?.match(/^Bearer\s+(.+)$/i)
  if (!match) {
    return res.status(401).json({ error: 'Sign in is required.' })
  }

  try {
    const { data, error } = await authClient.auth.getUser(match[1])
    if (error || !data.user) {
      const status = error && typeof error.status === 'number' && error.status >= 500 ? 503 : 401
      return res.status(status).json({
        error: status === 401 ? 'Your session is invalid or expired.' : 'Supabase Auth is temporarily unavailable.'
      })
    }

    const employee = await getDatabasePool().query(
      `SELECT id
       FROM public.employees
       WHERE auth_user_id = $1
         AND is_active = true
         AND lower(role) IN ('admin', 'hr admin', 'super admin')
       LIMIT 1`,
      [data.user.id]
    )
    if (!employee.rowCount) {
      return res.status(403).json({ error: 'An active employee administrator account is required.' })
    }

    res.locals.authUserId = data.user.id
    return next()
  } catch (error) {
    const code = error instanceof Error && 'code' in error ? String(error.code) : 'UNKNOWN'
    console.error(`Employee authorization failed (${code}).`)
    return res.status(503).json({ error: 'Could not verify employee administrator access.' })
  }
}
