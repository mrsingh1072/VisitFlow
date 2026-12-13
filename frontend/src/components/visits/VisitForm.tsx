import { useState } from 'react'
import type { FormEvent } from 'react'
import type { SiteVisit, VisitInput, VisitStatus } from '../../types'
import { VISIT_STATUSES } from '../../types'
import { useVisitActions } from '../../hooks/useMutations'
import { errorMessage } from '../../api/client'
import { changedFields } from '../../utils/format'
import { LeadPicker } from '../common/LeadPicker'
import { Dialog, FormError, FormFooter } from '../common/UI'
export function VisitForm({ record, initialLead = '', onClose }: { record?: SiteVisit; initialLead?: string; onClose: () => void }) {
  const original: VisitInput = record ? { lead_id: record.lead_id, property_name: record.property_name, property_location: record.property_location, visit_date: record.visit_date, visit_time: record.visit_time, status: record.status, notes: record.notes } : { lead_id: initialLead, property_name: '', property_location: '', visit_date: '', visit_time: '', status: 'Scheduled', notes: null }
  const [value, setValue] = useState(original)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const actions = useVisitActions()
  async function save(event: FormEvent) {
    event.preventDefault(); if (saving) return
    if (!value.lead_id || !value.property_name.trim() || !value.property_location.trim() || !value.visit_date || !value.visit_time) { setError('Choose a saved lead and complete all required visit details.'); return }
    const next = { ...value, property_name: value.property_name.trim(), property_location: value.property_location.trim(), notes: value.notes?.trim() || null }
    const changes = record ? changedFields(original, next) : next
    if (!Object.keys(changes).length) { setError('Make a change before saving.'); return }
    setSaving(true); setError(null)
    try { if (record) await actions.update(record.id, changes); else await actions.create(next); onClose() }
    catch (failure) { setError(errorMessage(failure)) } finally { setSaving(false) }
  }
  return <Dialog wide title={record ? 'Edit site visit' : 'Schedule a site visit'} description="Turn interest into a visit. All visit times are in IST." onClose={onClose} busy={saving}>
    <form onSubmit={event => void save(event)}><fieldset className="form-fields" disabled={saving}><div className="form-grid">
      <div className="full-width"><LeadPicker value={value.lead_id} onChange={lead_id => setValue(current => ({ ...current, lead_id }))} required /></div>
      <label>Property name <span className="required" aria-hidden="true">*</span><input required maxLength={200} value={value.property_name} onChange={event => setValue({ ...value, property_name: event.target.value })} /></label>
      <label>Property location <span className="required" aria-hidden="true">*</span><input required maxLength={200} value={value.property_location} onChange={event => setValue({ ...value, property_location: event.target.value })} /></label>
      <label>Visit date <span className="required" aria-hidden="true">*</span><input type="date" required value={value.visit_date} onChange={event => setValue({ ...value, visit_date: event.target.value })} /></label>
      <label>Visit time (IST) <span className="required" aria-hidden="true">*</span><input type="time" step={1} required value={value.visit_time} onChange={event => setValue({ ...value, visit_time: event.target.value })} /></label>
      <label>Status<select value={value.status} onChange={event => setValue({ ...value, status: event.target.value as VisitStatus })}>{VISIT_STATUSES.map(status => <option key={status}>{status}</option>)}</select></label>
      <label className="full-width">Notes<textarea rows={3} maxLength={10000} value={value.notes || ''} onChange={event => setValue({ ...value, notes: event.target.value })} /></label>
    </div>{record && <p className="field-hint">Changing the date or time marks the visit as Rescheduled, unless you change its status too.</p>}<FormError message={error} /></fieldset><FormFooter saving={saving} onCancel={onClose} label={record ? 'Save changes' : 'Schedule visit'} /></form>
  </Dialog>
}
