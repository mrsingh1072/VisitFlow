import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, advanceAuthEpoch, errorMessage, request } from '../api/client'
import { clearQueryCache } from '../hooks/useQuery'
export interface Account { id: string; name: string; email: string }
interface AuthState {
  user: Account | null; loading: boolean; error: string | null
  refresh: () => Promise<void>
  signIn: (email: string, password: string, name?: string) => Promise<void>
  logout: () => Promise<void>
}
const AuthContext = createContext<AuthState | null>(null)
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Account | null>(null)
  const [loading, setLoading] = useState(true), [error, setError] = useState<string | null>(null)
  const pendingRefresh = useRef<Promise<void> | null>(null)
  const refresh = useCallback(() => {
    if (pendingRefresh.current) return pendingRefresh.current
    setLoading(true); setError(null)
    const check = async () => {
      // A sleeping backend may need about a minute. Retry only this read;
      // never replay a login, registration or business write automatically.
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          const result = await request<{ user: Account }>('/api/auth/me', { timeoutMs: 30000 })
          setUser(result.user)
          return
        } catch (failure) {
          if (failure instanceof ApiError && failure.status === 401) { setUser(null); return }
          const transient = failure instanceof ApiError && [0, 502, 503, 504].includes(failure.status)
          if (!transient || attempt === 2) { setError(errorMessage(failure)); return }
          await new Promise(resolve => window.setTimeout(resolve, 2000 * (attempt + 1)))
        }
      }
    }
    pendingRefresh.current = check().finally(() => { pendingRefresh.current = null; setLoading(false) })
    return pendingRefresh.current
  }, [])
  useEffect(() => { void refresh() }, [refresh])
  useEffect(() => {
    const expired = () => { advanceAuthEpoch(); clearQueryCache(); setUser(null); setError(null) }
    window.addEventListener('visitflow:unauthorized', expired)
    return () => window.removeEventListener('visitflow:unauthorized', expired)
  }, [])
  async function signIn(email: string, password: string, name?: string) {
    const result = await request<{ user: Account }>(name === undefined ? '/api/auth/login' : '/api/auth/register',
      { method: 'POST', body: { email, password, ...(name === undefined ? {} : { name }) } })
    advanceAuthEpoch(); clearQueryCache(); setError(null); setUser(result.user)
  }
  async function logout() {
    await request<void>('/api/auth/logout', { method: 'POST' })
    advanceAuthEpoch(); clearQueryCache(); setUser(null); setError(null)
  }
  return <AuthContext.Provider value={{ user, loading, error, refresh, signIn, logout }}>{children}</AuthContext.Provider>
}
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('Account context unavailable')
  return value
}
