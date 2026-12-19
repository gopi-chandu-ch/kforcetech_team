import 'dotenv/config'
import { X509Certificate } from 'node:crypto'
import { existsSync, readFileSync } from 'node:fs'
import { Pool } from 'pg'
import { config } from '../config.js'

let databasePool: Pool | undefined

export function getDatabasePool(): Pool {
  if (!config.supabaseDbSslCaPath || !existsSync(config.supabaseDbSslCaPath)) {
    throw new Error('Supabase CA certificate is missing.')
  }
  if (!config.supabaseDbPassword) {
    throw new Error('SUPABASE_DB_PASSWORD is not configured.')
  }

  const ca = readFileSync(config.supabaseDbSslCaPath, 'utf8')
  new X509Certificate(ca)

  if (!databasePool) {
    databasePool = new Pool({
      host: config.supabaseDbHost,
      port: config.supabaseDbPort,
      database: config.supabaseDbName,
      user: config.supabaseDbUser,
      password: config.supabaseDbPassword,
      ssl: { ca, rejectUnauthorized: true },
      connectionTimeoutMillis: 10000,
      max: 5
    })
  }

  return databasePool
}
