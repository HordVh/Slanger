// In-memory LRU-style cache for the background service worker.
// Keys are "mode:text", values are the rewritten string.
const MAX_ENTRIES = 1000;
const store = new Map<string, string>();

export function getCached(key: string): string | undefined {
  return store.get(key);
}

export function setCached(key: string, value: string): void {
  if (store.size >= MAX_ENTRIES) {
    // Evict oldest entry
    const firstKey = store.keys().next().value;
    if (firstKey !== undefined) store.delete(firstKey);
  }
  store.set(key, value);
}
