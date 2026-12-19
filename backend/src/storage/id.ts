import { randomUUID } from 'crypto'

export function createId(prefix: string): string {
  const clean = prefix.replace(/[^a-zA-Z0-9]/g, '').toUpperCase()
  return `${clean}-${Date.now().toString(36).toUpperCase()}-${randomUUID().slice(0, 8).toUpperCase()}`
}
