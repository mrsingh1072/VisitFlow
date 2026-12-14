import type { QueryParams } from '../types'

function baseUrl() {
  const value = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8001').trim().replace(/\/+$/, '')
  try {
    const parsed = new URL(value)
    if (!['http:', 'https:'].includes(parsed.protocol) || parsed.username || parsed.password || parsed.search || parsed.hash) throw new Error()
    return value
  } catch {
    throw new Error('VITE_API_BASE_URL must be a public HTTP(S) API URL without credentials, query parameters or a fragment.')
  }
}
export const API_BASE_URL = baseUrl()
let authEpoch = 0
export function advanceAuthEpoch() { authEpoch += 1 }
export interface ApiDetail { location: (string | number)[]; message: string; type: string }
export class ApiError extends Error {
  constructor(message: string, public status = 0, public details: ApiDetail[] = []) { super(message); this.name = 'ApiError' }
}
export function errorMessage(error: unknown) { return error instanceof Error ? error.message : 'Something went wrong. Please try again.' }
export function queryString(params: QueryParams = {}) {
  const query = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => { if (value !== undefined && value !== '') query.set(key, String(value)) })
  const value = query.toString()
  return value ? '?' + value : ''
}
export async function request<T>(path: string, options: { method?: string; body?: unknown; timeoutMs?: number } = {}): Promise<T> {
  const requestEpoch = authEpoch
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), options.timeoutMs ?? 15000)
  try {
    const response = await fetch(API_BASE_URL + path, {
      method: options.method || 'GET', signal: controller.signal, credentials: 'include',
      headers: options.body === undefined ? { Accept: 'application/json' } : { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
    if (!response.ok) {
      if (response.status === 401 && !path.startsWith('/api/auth/') && requestEpoch === authEpoch)
        window.dispatchEvent(new Event('visitflow:unauthorized'))
      const payload = await response.json().catch(() => null)
      const details = Array.isArray(payload?.error?.details) ? payload.error.details as ApiDetail[] : []
      let message = payload?.error?.message || 'The request could not be completed. Please try again.'
      if (response.status === 422 && details.length) message = details.map(item => {
        const field = item.location.filter(part => part !== 'body').join(' ').replace(/_/g, ' ')
        return (field ? field + ': ' : '') + item.message.replace(/^Value error, /, '')
      }).join('. ')
      throw new ApiError(message, response.status, details)
    }
    if (response.status === 204) return undefined as T
    return await response.json() as T
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (controller.signal.aborted) throw new ApiError('The API took too long to respond. Please try again.')
    throw new ApiError('Unable to reach the backend. Check that it is running and try again.')
  } finally { window.clearTimeout(timeout) }
}
