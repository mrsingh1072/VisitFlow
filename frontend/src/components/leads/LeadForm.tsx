import { useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import type { Lead, LeadInput, LeadStatus } from '../../types'
import { LEAD_STATUSES } from '../../types'
import { useLeadActions } from '../../hooks/useMutations'
import { errorMessage } from '../../api/client'
import { changedFields } from '../../utils/format'
import { Dialog, FormError, FormFooter } from '../common/UI'

interface Draft { name: string; phone: string; email: string; budget: string; property_type: string; preferred_location: string; bedrooms: string; source: string; status: LeadStatus; notes: string }
const draft = (lead?: Lead): Draft => ({ name: lead?.name || '', phone: lead?.phone || '', email: lead?.email || '', budget: lead?.budget || '', property_type: lead?.property_type || '', preferred_location: lead?.preferred_location || '', bedrooms: lead?.bedrooms?.toString() ?? '', source: lead?.source || '', status: lead?.status || 'New', notes: lead?.notes || '' })
function payload(value: Draft): LeadInput {
  const digits = value.budget.trim().split('.')
  const budget = value.budget.trim() ? (digits[0].replace(/^0+(?=\d)/, '') || '0') + '.' + ((digits[1] || '') + '00').slice(0, 2) : null
  return { name: value.name.trim(), phone: value.phone.replace(/[ ()-]/g, ''), email: value.email.trim() || null, budget, property_type: value.property_type.trim(), preferred_location: value.preferred_location.trim(), bedrooms: value.bedrooms === '' ? null : Number(value.bedrooms), source: value.source.trim() || null, status: value.status, notes: value.notes.trim() || null }
}
export function LeadForm({ record, onClose }: { record?: Lead; onClose: () => void }) {
  const [value, setValue] = useState(() => draft(record))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const actions = useLeadActions()
  const change = (field: keyof Draft) => (event: ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => setValue(current => ({ ...current, [field]: event.target.value }))
  async function save(event: FormEvent) {
    event.preventDefault(); if (saving) return
    setError(null)
    if (!value.name.trim() || !value.property_type.trim() || !value.preferred_location.trim()) { setError('Name, property type and preferred location are required.'); return }
    if (!/^\+?[1-9][0-9]{9,14}$/.test(value.phone.replace(/[ ()-]/g, ''))) { setError('Enter a valid phone number with 10–15 digits and an optional leading +.'); return }
    if (value.budget && (!/^[0-9]{1,12}(\.[0-9]{1,2})?$/.test(value.budget.trim()) || Number(value.budget) <= 0)) { setError('Budget must be positive, with up to 12 whole digits and 2 decimal places.'); return }
    if (value.bedrooms !== '' && (!Number.isInteger(Number(value.bedrooms)) || Number(value.bedrooms) < 0 || Number(value.bedrooms) > 100)) { setError('Bedrooms must be a whole number from 0 to 100.'); return }
    const next = payload(value)
    const changes = record ? changedFields(payload(draft(record)), next) : next
    if (!Object.keys(changes).length) { setError('Make a change before saving.'); return }
    setSaving(true)
    try { if (record) await actions.update(record.id, changes); else await actions.create(next); onClose() }
    catch (failure) { setError(errorMessage(failure)) } finally { setSaving(false) }
  }
  return <Dialog wide title={record ? 'Edit lead' : 'Add a new lead'} description="Keep every enquiry organized, from the first conversation." onClose={onClose} busy={saving}>
    <form onSubmit={event => void save(event)}><fieldset disabled={saving} className="form-fields"><div className="form-grid">
      <label>Full name <span className="required" aria-hidden="true">*</span><input autoComplete="name" required maxLength={150} value={value.name} onChange={change('name')} placeholder="Customer’s full name" /></label>
      <label>Phone number <span className="required" aria-hidden="true">*</span><input type="tel" autoComplete="tel" required maxLength={40} value={value.phone} onChange={change('phone')} placeholder="+91" /></label>
      <label>Email address<input type="email" autoComplete="email" maxLength={254} value={value.email} onChange={change('email')} placeholder="name@example.com" /></label>
      <label>Budget (₹)<input inputMode="decimal" value={value.budget} onChange={change('budget')} placeholder="e.g. 5000000" maxLength={15} /></label>
      <label>Property type <span className="required" aria-hidden="true">*</span><input required maxLength={100} value={value.property_type} onChange={change('property_type')} placeholder="Apartment, villa, plot…" /></label>
      <label>Preferred location <span className="required" aria-hidden="true">*</span><input required maxLength={200} value={value.preferred_location} onChange={change('preferred_location')} placeholder="City or neighborhood" /></label>
      <label>Bedrooms<input type="number" min={0} max={100} step={1} value={value.bedrooms} onChange={change('bedrooms')} placeholder="Optional" /></label>
      <label>Source<input maxLength={100} value={value.source} onChange={change('source')} placeholder="Referral, website, walk-in…" /></label>
      <label>Status<select value={value.status} onChange={change('status')}>{LEAD_STATUSES.map(status => <option key={status}>{status}</option>)}</select></label>
      <label className="full-width">Notes<textarea rows={3} maxLength={10000} value={value.notes} onChange={change('notes')} placeholder="Preferences, context, or the next step…" /></label>
    </div><FormError message={error} /></fieldset><FormFooter saving={saving} onCancel={onClose} label={record ? 'Save changes' : 'Create lead'} /></form>
  </Dialog>
}
