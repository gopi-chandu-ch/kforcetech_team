import { readFile } from 'node:fs/promises'
import { getDatabasePool } from './pool.js'

const pool = getDatabasePool()
const client = await pool.connect()

try {
  const migration = await client.query(
    "SELECT 1 FROM app_private.schema_migrations WHERE version = '001_ats_schema'"
  )
  if (!migration.rowCount) {
    throw new Error('Apply database migrations before inserting demo data.')
  }

  const sql = await readFile(new URL('../../seeds/demo.sql', import.meta.url), 'utf8')
  await client.query('BEGIN')
  try {
    await client.query(sql)
    await client.query('COMMIT')
  } catch (error) {
    await client.query('ROLLBACK')
    throw error
  }

  const counts = await client.query(`
    SELECT 'employees' AS table_name, count(*)::int AS row_count
      FROM public.employees
      WHERE id IN ('a4000000-0000-4000-8000-000000000001', 'a4000000-0000-4000-8000-000000000002')
    UNION ALL
    SELECT 'candidates', count(*)::int FROM public.candidates
      WHERE id IN ('a4000000-0000-4000-8000-000000000101', 'a4000000-0000-4000-8000-000000000102', 'a4000000-0000-4000-8000-000000000103')
    UNION ALL
    SELECT 'interviews', count(*)::int FROM public.interviews
      WHERE id IN ('a4000000-0000-4000-8000-000000000201', 'a4000000-0000-4000-8000-000000000202')
    UNION ALL
    SELECT 'approvals', count(*)::int FROM public.approvals
      WHERE id = 'a4000000-0000-4000-8000-000000000301'
    UNION ALL
    SELECT 'notifications', count(*)::int FROM public.notifications
      WHERE id IN ('a4000000-0000-4000-8000-000000000401', 'a4000000-0000-4000-8000-000000000402')
    UNION ALL
    SELECT 'audit_logs', count(*)::int FROM public.audit_logs
      WHERE id = 'a4000000-0000-4000-8000-000000000501'
    ORDER BY table_name
  `)
  console.log(JSON.stringify({ seedVerified: true, demoRows: counts.rows }))
} catch (error) {
  const code = error instanceof Error && 'code' in error ? String(error.code) : 'SEED_FAILED'
  console.error(`Demo data seed failed (${code}).`)
  process.exitCode = 1
} finally {
  client.release()
  await pool.end()
}
