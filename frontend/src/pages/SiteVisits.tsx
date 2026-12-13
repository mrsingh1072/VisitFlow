import { useEffect, useState } from 'react'
import { CalendarDays, Check, Pencil, Plus, Trash2 } from 'lucide-react'
import type { SiteVisit } from '../types'
import { VISIT_STATUSES } from '../types'
import { useVisit, useVisits } from '../hooks/useData'
import { useVisitActions } from '../hooks/useMutations'
import { useListState } from '../hooks/useListState'
import { Badge, Button, ConfirmDelete, Dialog, EmptyState, ErrorState, PageHeader, Pagination, RefreshButton, Skeleton } from '../components/common/UI'
import { LeadName, LeadPicker } from '../components/common/LeadPicker'
import { VisitForm } from '../components/visits/VisitForm'
import { dateLabel, timeLabel, visitDateTime } from '../utils/format'
export default function SiteVisits() {
  const state = useListState()
  const [editId, setEditId] = useState<string>(), [deleting, setDeleting] = useState<SiteVisit>()
  const [leadFilter, setLeadFilter] = useState(Boolean(state.read('lead_id'))), [busy, setBusy] = useState<string>()
  const query = useVisits({ page: state.page, page_size: state.size, status: state.read('status'), date: state.read('date'), lead_id: state.read('lead_id') })
  const selected = useVisit(editId || state.read('visit') || undefined), actions = useVisitActions()
  const activeId = editId || state.read('visit')
  const closeEdit = () => { setEditId(undefined); state.update({ visit: '' }, false) }
  useEffect(() => { if (query.data && !query.loading && state.page > Math.max(1, Math.ceil(query.data.total / state.size))) state.update({ page: Math.max(1, Math.ceil(query.data.total / state.size)) }, false) }, [query.data, query.loading, state.page, state.size])
  const filtered = state.read('status') || state.read('date') || state.read('lead_id')
  const clear = () => state.update({ status: '', date: '', lead_id: '' })
  async function complete(record: SiteVisit) { setBusy(record.id); try { await actions.update(record.id, { status: 'Completed' }) } catch { /* The mutation hook displays the actual API failure. */ } finally { setBusy(undefined) } }
  return <><PageHeader title="Site Visits" description="Get the right people through the right doors." actions={<><RefreshButton loading={query.loading} onClick={() => void query.refetch()} /><Button variant="primary" onClick={() => state.update({ new: '1' }, false)}><Plus size={16} />Schedule visit</Button></>} />
    <section className="panel management-panel" aria-label="Site visit management"><div className="management-heading"><h2>Property visits <span className="count-pill">{query.data?.total ?? '—'}</span></h2><span className="muted">All dates and times in IST.</span></div><div className="filter-bar"><select aria-label="Filter visit status" value={state.read('status')} onChange={event => state.update({ status: event.target.value })}><option value="">All statuses</option>{VISIT_STATUSES.map(status => <option key={status}>{status}</option>)}</select><label className="inline-field">Visit date<input aria-label="Filter visit date" type="date" value={state.read('date')} onChange={event => state.update({ date: event.target.value })} /></label><Button variant="secondary" onClick={() => setLeadFilter(!leadFilter)} aria-expanded={leadFilter}>{state.read('lead_id') ? 'Lead filter applied' : 'Filter by lead'}</Button>{filtered && <Button variant="ghost" onClick={clear}>Clear filters</Button>}</div>
      {leadFilter && <div className="expanded-filter"><LeadPicker value={state.read('lead_id')} onChange={lead_id => state.update({ lead_id })} label="Filter by customer" /></div>}
      {query.error && <ErrorState message={query.error} onRetry={() => void query.refetch()} />}
      {query.loading && !query.data ? <Skeleton /> : query.data && (query.data.items.length ? <div className="table-wrap"><table className="data-table"><thead><tr><th>Property</th><th>Customer</th><th>Date &amp; time</th><th>Status</th><th className="actions-heading">Actions</th></tr></thead><tbody>{query.data.items.map(visit => <tr key={visit.id}><td data-label="Property"><div className="cell-stack"><button className="record-name text-button" onClick={() => setEditId(visit.id)}>{visit.property_name}</button><small>{visit.property_location}</small></div></td><td data-label="Customer"><LeadName id={visit.lead_id} /></td><td data-label="Date & time"><div className="cell-stack"><span>{dateLabel(visit.visit_date)}</span><small>{timeLabel(visitDateTime(visit.visit_date, visit.visit_time))} IST</small></div></td><td data-label="Status"><Badge status={visit.status} /></td><td data-label="Actions"><div className="row-actions">{['Scheduled', 'Rescheduled'].includes(visit.status) && <button className="icon-button" disabled={busy === visit.id} aria-label={'Mark ' + visit.property_name + ' completed'} onClick={() => void complete(visit)}><Check size={17} /></button>}<button className="icon-button" aria-label={'Edit ' + visit.property_name} onClick={() => setEditId(visit.id)}><Pencil size={15} /></button><button className="icon-button danger-icon" aria-label={'Delete ' + visit.property_name} onClick={() => setDeleting(visit)}><Trash2 size={15} /></button></div></td></tr>)}</tbody></table></div> : <EmptyState icon={CalendarDays} title={filtered ? 'No visits match these filters' : 'Make the next visit happen'} description={filtered ? 'Choose another status, date, or customer.' : 'Bring an interested customer one step closer to their next property.'} action={filtered ? <Button onClick={clear}>Clear filters</Button> : <Button variant="primary" onClick={() => state.update({ new: '1' }, false)}><Plus size={16} />Schedule first visit</Button>} />)}
      {query.data && <Pagination total={query.data.total} page={state.page} size={state.size} onPage={page => state.update({ page }, false)} onSize={page_size => state.update({ page_size })} />}
    </section>
    {state.read('new') === '1' && <VisitForm initialLead={state.read('lead_id')} onClose={() => state.update({ new: '' }, false)} />}
    {activeId && (selected.data ? <VisitForm key={activeId} record={selected.data} onClose={closeEdit} /> : <Dialog title="Edit site visit" onClose={closeEdit}>{selected.error ? <ErrorState message={selected.error} onRetry={() => void selected.refetch()} /> : <Skeleton rows={3} />}</Dialog>)}
    {deleting && <ConfirmDelete label={deleting.property_name} remove={() => actions.remove(deleting.id)} onClose={() => setDeleting(undefined)} />}
  </>
}
