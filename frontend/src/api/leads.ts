import { queryString, request } from './client'
import type { Lead, LeadInput, Page, QueryParams } from '../types'
export const leadsApi = {
  list: (params: QueryParams = {}) => request<Page<Lead>>('/api/leads' + queryString(params)),
  get: (id: string) => request<Lead>('/api/leads/' + encodeURIComponent(id)),
  create: (body: LeadInput) => request<Lead>('/api/leads', { method: 'POST', body }),
  update: (id: string, body: Partial<LeadInput>) => request<Lead>('/api/leads/' + encodeURIComponent(id), { method: 'PATCH', body }),
  remove: (id: string) => request<void>('/api/leads/' + encodeURIComponent(id), { method: 'DELETE' }),
}
