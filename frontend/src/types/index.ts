export const LEAD_STATUSES = ['New', 'Contacted', 'Interested', 'Converted', 'Lost'] as const
export const VISIT_STATUSES = ['Scheduled', 'Completed', 'Cancelled', 'Rescheduled'] as const
export const FOLLOWUP_STATUSES = ['Pending', 'Completed', 'Cancelled'] as const
export type LeadStatus = typeof LEAD_STATUSES[number]
export type VisitStatus = typeof VISIT_STATUSES[number]
export type FollowUpStatus = typeof FOLLOWUP_STATUSES[number]
export interface RecordBase { id: string; created_at: string; updated_at: string }
export interface Lead extends RecordBase {
  name: string; phone: string; email: string | null; budget: string | null
  property_type: string; preferred_location: string; bedrooms: number | null
  source: string | null; status: LeadStatus; notes: string | null
}
export interface SiteVisit extends RecordBase {
  lead_id: string; property_name: string; property_location: string
  visit_date: string; visit_time: string; status: VisitStatus; notes: string | null
}
export interface FollowUp extends RecordBase {
  lead_id: string; title: string; due_date: string; status: FollowUpStatus; notes: string | null
}
export type LeadInput = Omit<Lead, keyof RecordBase>
export type VisitInput = Omit<SiteVisit, keyof RecordBase>
export type FollowUpInput = Omit<FollowUp, keyof RecordBase>
export interface Page<T> { items: T[]; total: number; page: number; page_size: number }
export type QueryParams = Record<string, string | number | undefined>
export interface DashboardStats {
  total_leads: number; new_leads: number; contacted_leads: number; interested_leads: number
  converted_leads: number; lost_leads: number; total_visits: number; upcoming_visits: number
  completed_visits: number; cancelled_visits: number; pending_followups: number; completed_followups: number
  recent_leads: Lead[]; upcoming_site_visits: SiteVisit[]
}
