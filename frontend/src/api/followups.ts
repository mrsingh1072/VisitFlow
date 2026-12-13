import { queryString, request } from './client'
import type { FollowUp, FollowUpInput, Page, QueryParams } from '../types'
export const followupsApi = {
  list: (params: QueryParams = {}) => request<Page<FollowUp>>('/api/followups' + queryString(params)),
  get: (id: string) => request<FollowUp>('/api/followups/' + encodeURIComponent(id)),
  create: (body: FollowUpInput) => request<FollowUp>('/api/followups', { method: 'POST', body }),
  update: (id: string, body: Partial<FollowUpInput>) => request<FollowUp>('/api/followups/' + encodeURIComponent(id), { method: 'PATCH', body }),
  remove: (id: string) => request<void>('/api/followups/' + encodeURIComponent(id), { method: 'DELETE' }),
}
