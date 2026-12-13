import { useCallback, useEffect, useMemo, useSyncExternalStore } from 'react'
import { errorMessage } from '../api/client'
interface State<T> { data?: T; error: string | null; loading: boolean; updatedAt: number }
interface Entry { state: State<unknown>; listeners: Set<() => void>; fetcher: () => Promise<unknown>; promise?: Promise<void>; version: number }
const cache = new Map<string, Entry>()
export function clearQueryCache() { cache.clear() }
const empty: Entry = { state: { error: null, loading: false, updatedAt: 0 }, listeners: new Set(), fetcher: async () => undefined, version: 0 }
const emit = (entry: Entry) => entry.listeners.forEach(listener => listener())
function getEntry(key: string) {
  if (!cache.has(key)) cache.set(key, { state: { error: null, loading: true, updatedAt: 0 }, listeners: new Set(), fetcher: async () => undefined, version: 0 })
  return cache.get(key)!
}
async function load(entry: Entry, force = false) {
  if (entry.promise) return entry.promise
  if (!force && entry.state.data !== undefined && Date.now() - entry.state.updatedAt < 15000) return
  const version = entry.version
  entry.state = { ...entry.state, loading: true, error: null }
  emit(entry)
  entry.promise = (async () => {
    try {
      const data = await entry.fetcher()
      if (entry.version === version) entry.state = { data, error: null, loading: false, updatedAt: Date.now() }
    } catch (error) {
      if (entry.version === version) entry.state = { ...entry.state, loading: false, error: errorMessage(error) }
    } finally {
      entry.promise = undefined
      if (entry.version !== version) { void load(entry, true) }
      else emit(entry)
    }
  })()
  return entry.promise
}
export function invalidateData(prefixes = ['leads:', 'visits:', 'followups:', 'dashboard:']) {
  cache.forEach((entry, key) => {
    if (prefixes.some(prefix => key.startsWith(prefix))) {
      entry.version += 1
      entry.state = { ...entry.state, updatedAt: 0 }
      if (entry.listeners.size) void load(entry, true)
    }
  })
}
window.addEventListener('focus', () => cache.forEach(entry => { if (entry.listeners.size) void load(entry, true) }))
export function useQuery<T>(key: string | null, fetcher: () => Promise<T>) {
  const entry = useMemo(() => key ? getEntry(key) : empty, [key])
  if (key) entry.fetcher = fetcher
  const subscribe = useCallback((listener: () => void) => { entry.listeners.add(listener); return () => { entry.listeners.delete(listener) } }, [entry])
  const snapshot = useCallback(() => entry.state as State<T>, [entry])
  const state = useSyncExternalStore(subscribe, snapshot)
  useEffect(() => { if (key) void load(entry) }, [entry, key])
  return { ...state, refetch: () => load(entry, true) }
}
