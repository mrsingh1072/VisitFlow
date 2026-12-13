import { leadsApi } from '../api/leads'
import { visitsApi } from '../api/visits'
import { followupsApi } from '../api/followups'
import { dashboardApi, healthApi } from '../api/dashboard'
import { queryString } from '../api/client'
import type { QueryParams } from '../types'
import { useQuery } from './useQuery'
export const useLeads = (params: QueryParams = {}) => useQuery('leads:list' + queryString(params), () => leadsApi.list(params))
export const useLead = (id?: string) => useQuery(id ? 'leads:item:' + id : null, () => leadsApi.get(id!))
export const useVisits = (params: QueryParams = {}) => useQuery('visits:list' + queryString(params), () => visitsApi.list(params))
export const useVisit = (id?: string) => useQuery(id ? 'visits:item:' + id : null, () => visitsApi.get(id!))
export const useFollowUps = (params: QueryParams = {}) => useQuery('followups:list' + queryString(params), () => followupsApi.list(params))
export const useFollowUp = (id?: string) => useQuery(id ? 'followups:item:' + id : null, () => followupsApi.get(id!))
export const useDashboard = () => useQuery('dashboard:stats', dashboardApi.stats)
export const useHealth = () => useQuery('health:status', healthApi.get)
