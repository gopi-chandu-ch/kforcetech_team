import fs from 'fs/promises'
import path from 'path'

const queues = new Map<string, Promise<void>>()

async function withQueue<T>(key: string, fn: () => Promise<T>): Promise<T> {
  const prev = queues.get(key) ?? Promise.resolve()
  let release!: () => void
  const current = new Promise<void>(r => { release = r })
  queues.set(key, prev.then(() => current))
  await prev.catch(() => {})
  try { return await fn() } finally { release(); if (queues.get(key) === current) queues.delete(key) }
}

export async function readJson<T>(filePath: string, fallback: T): Promise<T> {
  try { return JSON.parse(await fs.readFile(filePath, 'utf8')) as T } catch { return fallback }
}

export async function writeJsonAtomic(filePath: string, data: unknown): Promise<void> {
  await withQueue(filePath, async () => {
    await fs.mkdir(path.dirname(filePath), { recursive: true })
    const tmp = `${filePath}.${process.pid}.${Date.now()}.tmp`
    await fs.writeFile(tmp, JSON.stringify(data, null, 2), 'utf8')
    await fs.rename(tmp, filePath)
  })
}
