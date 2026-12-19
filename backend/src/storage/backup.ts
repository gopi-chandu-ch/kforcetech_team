import fs from 'fs/promises'
import path from 'path'
import { config } from '../config.js'

export async function createBackup(label = 'manual') {
  const ts = new Date().toISOString().replace(/[:.]/g, '-')
  const dir = path.join(config.backupDir, `${ts}-${label}`)
  await fs.mkdir(dir, { recursive: true })
  await fs.cp(config.dataDir, path.join(dir, 'data'), { recursive: true })
  await fs.cp(config.uploadDir, path.join(dir, 'uploads'), { recursive: true })
  await fs.writeFile(path.join(dir, 'backup.json'), JSON.stringify({ createdAt: new Date().toISOString(), label }, null, 2))
  return dir
}
