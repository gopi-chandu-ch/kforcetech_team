import path from 'path'
import { fileURLToPath } from 'url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(__dirname, '..')

export const config = {
  port: Number(process.env.PORT || 4000),
  host: process.env.HOST || '0.0.0.0',
  clientOrigin: process.env.CLIENT_ORIGIN || 'http://localhost:5173',
  dataDir: path.resolve(root, process.env.DATA_DIR || './data'),
  uploadDir: path.resolve(root, process.env.UPLOAD_DIR || './uploads'),
  backupDir: path.resolve(root, process.env.BACKUP_DIR || '../backups'),
  sessionSecret: process.env.SESSION_SECRET || 'change-me-in-production',
  supabaseUrl: process.env.SUPABASE_URL,
  supabasePublishableKey: process.env.SUPABASE_PUBLISHABLE_KEY,
  supabaseDbHost: process.env.SUPABASE_DB_HOST || 'db.vizjlqqtcobqrwlsstub.supabase.co',
  supabaseDbPort: Number(process.env.SUPABASE_DB_PORT || 5432),
  supabaseDbName: process.env.SUPABASE_DB_NAME || 'postgres',
  supabaseDbUser: process.env.SUPABASE_DB_USER || 'postgres',
  supabaseDbPassword: process.env.SUPABASE_DB_PASSWORD,
  supabaseDbSslCaPath: process.env.SUPABASE_DB_SSL_CA_PATH
    ? path.resolve(root, process.env.SUPABASE_DB_SSL_CA_PATH)
    : undefined,
}
