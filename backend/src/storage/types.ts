export interface Repository<T extends { id: string }> {
  all(): Promise<T[]>
  getById(id: string): Promise<T | null>
  saveAll(records: T[]): Promise<void>
  insert(record: T): Promise<T>
  update(id: string, patch: Partial<T>): Promise<T | null>
}
