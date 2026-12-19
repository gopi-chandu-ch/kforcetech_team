// IndexedDB + In-Memory Registry for Original Uploaded Candidate Resume Files

const DB_NAME = 'kforcetech_ats_db';
const STORE_NAME = 'resume_files';
const DB_VERSION = 1;

// Global in-memory cache for ultra-fast synchronous lookup
const memoryFileMap = new Map<string, { blob: Blob | File; fileName: string }>();

// Ensure window global cache
if (typeof window !== 'undefined') {
  (window as any).__KFT_RESUME_MAP = (window as any).__KFT_RESUME_MAP || memoryFileMap;
}

/**
 * Open or initialize IndexedDB for persistent binary file retention
 */
function openDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof window === 'undefined' || !window.indexedDB) {
      reject(new Error('IndexedDB not supported'));
      return;
    }

    const request = window.indexedDB.open(DB_NAME, DB_VERSION);

    request.onupgradeneeded = (event: any) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'key' });
      }
    };

    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

/**
 * Normalizes a key for multi-index lookup
 */
function normalizeKey(str: string): string {
  return str.toLowerCase().replace(/[^a-z0-9]/g, '_');
}

/**
 * Store an uploaded resume file (File or Blob) under multiple keys
 * for foolproof retrieval (by ID, by candidate name, by file name, and latest)
 */
export async function registerCandidateFile(
  candidateId: string,
  file: File | Blob,
  fileName?: string,
  candidateName?: string
): Promise<void> {
  const resolvedFileName = fileName || (file instanceof File ? file.name : 'Candidate_Resume.pdf');
  const record = { blob: file, fileName: resolvedFileName };

  // 1. Save in memory cache under all lookup variations
  memoryFileMap.set(candidateId, record);
  memoryFileMap.set(normalizeKey(candidateId), record);
  memoryFileMap.set(resolvedFileName, record);
  memoryFileMap.set(normalizeKey(resolvedFileName), record);
  memoryFileMap.set('latest_uploaded_file', record);

  if (candidateName) {
    memoryFileMap.set(normalizeKey(candidateName), record);
  }

  // 2. Persist to IndexedDB so it survives page reloads, role switches, and navigation
  try {
    const db = await openDB();
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);

    const keysToStore = [
      candidateId,
      normalizeKey(candidateId),
      resolvedFileName,
      normalizeKey(resolvedFileName),
      'latest_uploaded_file',
    ];

    if (candidateName) {
      keysToStore.push(normalizeKey(candidateName));
    }

    for (const key of keysToStore) {
      store.put({
        key,
        blob: file,
        fileName: resolvedFileName,
        fileType: file.type || 'application/pdf',
        updatedAt: Date.now(),
      });
    }

    return new Promise((resolve, reject) => {
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  } catch (err) {
    console.warn('Could not persist file to IndexedDB, using memory cache:', err);
  }
}

/**
 * Synchronous lookup in memory cache
 */
export function getCandidateFile(candidateIdOrName: string): { blob: Blob | File; fileName: string } | null {
  if (!candidateIdOrName) return null;

  // Try exact key
  if (memoryFileMap.has(candidateIdOrName)) {
    return memoryFileMap.get(candidateIdOrName)!;
  }

  // Try normalized key
  const norm = normalizeKey(candidateIdOrName);
  if (memoryFileMap.has(norm)) {
    return memoryFileMap.get(norm)!;
  }

  // Try partial match across keys
  for (const [key, val] of memoryFileMap.entries()) {
    if (key.includes(norm) || norm.includes(key)) {
      return val;
    }
  }

  // Fallback to latest uploaded file if present
  if (memoryFileMap.has('latest_uploaded_file')) {
    return memoryFileMap.get('latest_uploaded_file')!;
  }

  return null;
}

/**
 * Asynchronous lookup: checks memory cache first, then falls back to IndexedDB
 */
export async function getCandidateFileAsync(
  candidateId: string,
  candidateName?: string,
  fileName?: string
): Promise<{ blob: Blob | File; fileName: string } | null> {
  // 1. Try memory cache first
  const fromMemory =
    getCandidateFile(candidateId) ||
    (fileName ? getCandidateFile(fileName) : null) ||
    (candidateName ? getCandidateFile(candidateName) : null);

  if (fromMemory) return fromMemory;

  // 2. Try IndexedDB
  try {
    const db = await openDB();
    const tx = db.transaction(STORE_NAME, 'readonly');
    const store = tx.objectStore(STORE_NAME);

    const keysToTry = [
      candidateId,
      normalizeKey(candidateId),
      fileName,
      fileName ? normalizeKey(fileName) : null,
      candidateName ? normalizeKey(candidateName) : null,
      'latest_uploaded_file',
    ].filter(Boolean) as string[];

    for (const key of keysToTry) {
      const result = await new Promise<any>((resolve) => {
        const req = store.get(key);
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => resolve(null);
      });

      if (result && result.blob) {
        const record = { blob: result.blob, fileName: result.fileName || 'Candidate_Resume.pdf' };
        // Populate memory cache for future instant lookups
        memoryFileMap.set(candidateId, record);
        return record;
      }
    }
  } catch (err) {
    console.warn('Error fetching from IndexedDB:', err);
  }

  return null;
}
