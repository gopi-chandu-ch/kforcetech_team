import { config } from '../config.js'
import { JsonRepository, repoPath } from './repository.js'

export type BaseRecord = { id: string; [k: string]: unknown }

export const stores = {
  candidates: new JsonRepository<BaseRecord>(repoPath(config.dataDir, 'candidates.json')),
  employees: new JsonRepository<BaseRecord>(repoPath(config.dataDir, 'employees.json')),
  notifications: new JsonRepository<BaseRecord>(repoPath(config.dataDir, 'notifications.json')),
  interviews: new JsonRepository<BaseRecord>(repoPath(config.dataDir, 'interviews.json')),
  approvals: new JsonRepository<BaseRecord>(repoPath(config.dataDir, 'approvals.json')),
  auditLogs: new JsonRepository<BaseRecord>(repoPath(config.dataDir, 'audit-logs.json')),
}
