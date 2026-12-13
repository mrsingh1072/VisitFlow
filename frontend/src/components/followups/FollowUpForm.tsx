import { useState } from 'react'
import type { FormEvent } from 'react'
import type { FollowUp, FollowUpInput, FollowUpStatus } from '../../types'
import { FOLLOWUP_STATUSES } from '../../types'
import { useFollowUpActions } from '../../hooks/useMutations'
import { errorMessage } from '../../api/client'
import { changedFields, dueIso, istInput } from '../../utils/format'
import { LeadPicker } from '../common/LeadPicker'
import { Dialog, FormError, FormFooter } from '../common/UI'
export function FollowUpForm({ record, initialLead = '', onClose }: { record?: FollowUp; initialLead?: string; onClose: () => void }) {
  const [value, setValue] = useState({ lead_id: record?.lead_id || initialLead, title: record?.title || '', due: record ? istInput(record.due_date) : '', status: record?.status || 'Pending' as FollowUpStatus, notes: record?.notes || '' })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const actions = useFollowUpActions()
  async function save(event: FormEvent) {
    event.preventDefault(); if (saving) return
    if (!value.lead_id || !value.title.trim() || !value.due) { setError('Choose a saved lead, title, and due date.'); return }
    setError(null)
    let next: FollowUpInput
    try { next = { lead_id: value.lead_id, title: value.title.trim(), due_date: dueIso(value.due), status: value.status, notes: value.notes.trim() || null } }
    catch { setError('Choose a valid due date and time.'); return }
    const original: FollowUpInput | undefined = record ? { lead_id: record.lead_id, title: record.title, due_date: dueIso(istInput(record.due_date)), status: record.status, notes: record.notes } : undefined
    const changes = original ? changedFields(original, next) : next
    if (!Object.keys(changes).length) { setError('Make a change before saving.'); return }
    setSaving(true)
    try { if (record) await actions.update(record.id, changes); else await actions.create(next); onClose() }
    catch (failure) { setError(errorMessage(failure)) } finally { setSaving(false) }
  }
  return <Dialog wide title={record ? 'Edit follow-up' : 'Create a follow-up'} description="Keep the next conversation on your radar." onClose={onClose} busy={saving}>
    <form onSubmit={event => void save(event)}><fieldset className="form-fields" disabled={saving}><div className="form-grid">
      <div className="full-width"><LeadPicker value={value.lead_id} onChange={lead_id => setValue({ ...value, lead_id })} required /></div>
      <label className="full-width">Title <span className="required" aria-hidden="true">*</span><input required maxLength={200} value={value.title} onChange={event => setValue({ ...value, title: event.target.value })} placeholder="What would you like to follow up on?" /></label>
      <label>Due date &amp; time (IST) <span className="required" aria-hidden="true">*</span><input type="datetime-local" required value={value.due} onChange={event => setValue({ ...value, due: event.target.value })} /></label>
      <label>Status<select value={value.status} onChange={event => setValue({ ...value, status: event.target.value as FollowUpStatus })}>{FOLLOWUP_STATUSES.map(status => <option key={status}>{status}</option>)}</select></label>
      <label className="full-width">Notes<textarea rows={3} maxLength={10000} value={value.notes} onChange={event => setValue({ ...value, notes: event.target.value })} /></label>
    </div><FormError message={error} /></fieldset><FormFooter saving={saving} onCancel={onClose} label={record ? 'Save changes' : 'Create follow-up'} /></form>
  </Dialog>
}
