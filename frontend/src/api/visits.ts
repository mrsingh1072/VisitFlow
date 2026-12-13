import { queryString, request } from './client'
import type { SiteVisit, VisitInput, Page, QueryParams } from '../types'
export const visitsApi = {
  list: (params: QueryParams = {}) => request<Page<SiteVisit>>('/api/visits' + queryString(params)),
  get: (id: string) => request<SiteVisit>('/api/visits/' + encodeURIComponent(id)),
  create: (body: VisitInput) => request<SiteVisit>('/api/visits', { method: 'POST', body }),
  update: (id: string, body: Partial<VisitInput>) => request<SiteVisit>('/api/visits/' + encodeURIComponent(id), { method: 'PATCH', body }),
  remove: (id: string) => request<void>('/api/visits/' + encodeURIComponent(id), { method: 'DELETE' }),
}
