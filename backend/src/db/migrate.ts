import { readdir, readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { getDatabasePool } from './pool.js'

const migrationsDirectory = fileURLToPath(new URL('../../migrations/', import.meta.url))
const pool = getDatabasePool()
const client = await pool.connect()

try {
  await client.query('BEGIN')
  await client.query('CREATE SCHEMA IF NOT EXISTS app_private')
  await client.query(`
    CREATE TABLE IF NOT EXISTS app_private.schema_migrations (
      version text PRIMARY KEY,
      applied_at timestamptz NOT NULL DEFAULT now()
    )
  `)
  await client.query('COMMIT')

  const migrationFiles = (await readdir(migrationsDirectory))
    .filter(file => /^\d+_[\w-]+\.sql$/.test(file))
    .sort()

  for (const file of migrationFiles) {
    const version = file.slice(0, -4)
    const applied = await client.query(
      'SELECT 1 FROM app_private.schema_migrations WHERE version = $1',
      [version]
    )
    if (applied.rowCount) continue

    const sql = await readFile(new URL(`../../migrations/${file}`, import.meta.url), 'utf8')
    await client.query('BEGIN')
    try {
      await client.query(sql)
      await client.query(
        'INSERT INTO app_private.schema_migrations (version) VALUES ($1) ON CONFLICT DO NOTHING',
        [version]
      )
      await client.query('COMMIT')
      console.log(`Applied migration ${version}.`)
    } catch (error) {
      await client.query('ROLLBACK')
      throw error
    }
  }
} catch (error) {
  const code = error instanceof Error && 'code' in error ? String(error.code) : 'MIGRATION_FAILED'
  console.error(`Database migration failed (${code}).`)
  process.exitCode = 1
} finally {
  client.release()
  await pool.end()
}
