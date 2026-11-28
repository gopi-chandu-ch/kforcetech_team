import { Router } from 'express'
import { createClient } from '@supabase/supabase-js'
import { config } from '../config.js'
import { getDatabasePool } from '../db/pool.js'

const router = Router()

router.get('/', (_req, res) => res.json({ ok: true, service: 'kforcetech-ats' }))

router.get('/supabase/database', async (_req, res) => {
  try {
    await getDatabasePool().query('SELECT 1')
    return res.json({
      ok: true,
      service: 'supabase-database',
      connected: true
    })
  } catch (error) {
    const code = error instanceof Error && 'code' in error ? String(error.code) : 'UNKNOWN'
    console.error(`Supabase database health check failed (${code}).`)
    return res.status(502).json({
      ok: false,
      service: 'supabase-database',
      connected: false,
      error: 'Could not connect. Check SUPABASE_DB_PASSWORD, the database credentials, and network access.'
    })
  }
})

router.get('/supabase', async (_req, res) => {
  const { supabaseUrl, supabasePublishableKey } = config
  if (!supabaseUrl || !supabasePublishableKey) {
    return res.status(503).json({
      ok: false,
      service: 'supabase',
      error: 'SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be configured.'
    })
  }

  try {
    const apiResponse = await fetch(`${supabaseUrl.replace(/\/+$/, '')}/rest/v1/`, {
      headers: {
        apikey: supabasePublishableKey,
        Authorization: `Bearer ${supabasePublishableKey}`
      },
      signal: AbortSignal.timeout(5000)
    })

    if (!apiResponse.ok) {
      const apiErrorCode = apiResponse.headers.get('sb-error-code')
      return res.status(502).json({
        ok: false,
        service: 'supabase',
        error: `Supabase REST API returned HTTP ${apiResponse.status}${apiErrorCode ? ` (${apiErrorCode})` : ''}.`
      })
    }

    const supabase = createClient(supabaseUrl, supabasePublishableKey, {
      auth: { autoRefreshToken: false, persistSession: false }
    })
    const { error } = await supabase.from('todos').select('name').limit(1)

    if (error) {
      return res.json({
        ok: true,
        service: 'supabase',
        connected: true,
        todosTableAccessible: false,
        message: 'Supabase is reachable, but public.todos could not be read. Check that the table exists and SELECT is allowed by its RLS policy.'
      })
    }

    return res.json({
      ok: true,
      service: 'supabase',
      connected: true,
      todosTableAccessible: true
    })
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Unknown connection error.'
    console.error(`Supabase health check failed: ${message}`)
    return res.status(502).json({
      ok: false,
      service: 'supabase',
      connected: false,
      error: 'Could not reach Supabase. Check the URL, publishable key, and network connection.'
    })
  }
})

export default router
