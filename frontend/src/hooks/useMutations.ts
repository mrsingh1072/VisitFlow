import { leadsApi } from '../api/leads'
import { visitsApi } from '../api/visits'
import { followupsApi } from '../api/followups'
import { errorMessage } from '../api/client'
import { useToast } from '../components/common/ToastProvider'
import type { LeadInput, VisitInput, FollowUpInput } from '../types'
import { invalidateData } from './useQuery'
function useMutation() {
  const notify = useToast()
  return async <T,>(operation: () => Promise<T>, message: string): Promise<T> => {
    try {
      const result = await operation()
      invalidateData()
      notify(message)
      return result
    } catch (error) { notify(errorMessage(error), 'error'); throw error }
  }
}
export function useLeadActions() {
  const run = useMutation()
  return {
    create: (body: LeadInput) => run(() => leadsApi.create(body), 'Lead created successfully.'),
    update: (id: string, body: Partial<LeadInput>) => run(() => leadsApi.update(id, body), 'Lead updated successfully.'),
    remove: (id: string) => run(() => leadsApi.remove(id), 'Lead deleted.'),
  }
}
export function useVisitActions() {
  const run = useMutation()
  return {
    create: (body: VisitInput) => run(() => visitsApi.create(body), 'Site visit scheduled.'),
    update: (id: string, body: Partial<VisitInput>) => run(() => visitsApi.update(id, body), 'Site visit updated.'),
    remove: (id: string) => run(() => visitsApi.remove(id), 'Site visit deleted.'),
  }
}
export function useFollowUpActions() {
  const run = useMutation()
  return {
    create: (body: FollowUpInput) => run(() => followupsApi.create(body), 'Follow-up created.'),
    update: (id: string, body: Partial<FollowUpInput>) => run(() => followupsApi.update(id, body), 'Follow-up updated.'),
    remove: (id: string) => run(() => followupsApi.remove(id), 'Follow-up deleted.'),
  }
}
