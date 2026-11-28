import fs from 'fs/promises'
import path from 'path'
import { config } from '../config.js'

const files = [
  'candidates.json','employees.json','notifications.json','interviews.json',
  'approvals.json','audit-logs.json','settings.json'
]

export async function ensureStorage() {
  await fs.mkdir(config.dataDir, { recursive: true })
  await fs.mkdir(path.join(config.uploadDir, 'resumes'), { recursive: true })
  await fs.mkdir(path.join(config.uploadDir, 'documents'), { recursive: true })
  await fs.mkdir(config.backupDir, { recursive: true })
  for (const file of files) {
    const p = path.join(config.dataDir, file)
    try { await fs.access(p) } catch { await fs.writeFile(p, '[]\n', 'utf8') }
  }
  const settingsPath = path.join(config.dataDir, 'settings.json')
  const raw = await fs.readFile(settingsPath, 'utf8').catch(() => '[]')
  if (raw.trim() === '[]') {
    await fs.writeFile(settingsPath, JSON.stringify({ appName: 'KforceTech ATS', initializedAt: new Date().toISOString() }, null, 2), 'utf8')
  }
}
