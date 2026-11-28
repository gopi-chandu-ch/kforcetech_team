import path from 'path'
import { readJson, writeJsonAtomic } from './jsonStore.js'
import type { Repository } from './types.js'

export class JsonRepository<T extends { id: string }> implements Repository<T> {
  constructor(private filePath: string, private validate?: (record: T) => T) {}

  async all(): Promise<T[]> {
    const data = await readJson<unknown>(this.filePath, [])
    return Array.isArray(data) ? (data as T[]) : []
  }

  async getById(id: string): Promise<T | null> {
    const items = await this.all()
    return items.find(i => i.id === id) ?? null
  }

  async saveAll(records: T[]): Promise<void> {
    const next = this.validate ? records.map(this.validate) : records
    await writeJsonAtomic(this.filePath, next)
  }

  async insert(record: T): Promise<T> {
    const items = await this.all()
    const next = this.validate ? this.validate(record) : record
    items.push(next)
    await this.saveAll(items)
    return next
  }

  async update(id: string, patch: Partial<T>): Promise<T | null> {
    const items = await this.all()
    const idx = items.findIndex(i => i.id === id)
    if (idx < 0) return null
    const merged = { ...items[idx], ...patch, id } as T
    items[idx] = this.validate ? this.validate(merged) : merged
    await this.saveAll(items)
    return items[idx]
  }
}

export function repoPath(dataDir: string, file: string) {
  return path.join(dataDir, file)
}
