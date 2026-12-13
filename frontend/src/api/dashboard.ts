import { request } from './client'
import type { DashboardStats } from '../types'
export const dashboardApi = { stats: () => request<DashboardStats>('/api/dashboard/stats') }
export const healthApi = { get: () => request<{ status: string }>('/health') }
