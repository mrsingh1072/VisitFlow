import { useEffect, useState } from 'react'
import { Check, CircleCheck, Pencil, Plus, Trash2, X } from 'lucide-react'
import type { FollowUp, FollowUpStatus } from '../types'
import { FOLLOWUP_STATUSES } from '../types'
import { useFollowUp, useFollowUps } from '../hooks/useData'
import { useFollowUpActions } from '../hooks/useMutations'
import { useListState } from '../hooks/useListState'
import { Badge, Button, ConfirmDelete, Dialog, EmptyState, ErrorState, PageHeader, Pagination, RefreshButton, Skeleton } from '../components/common/UI'
import { LeadName, LeadPicker } from '../components/common/LeadPicker'
import { FollowUpForm } from '../components/followups/FollowUpForm'
import { dateLabel, timeLabel } from '../utils/format'
export default function FollowUps() {
  const state = useListState()
  const [editId, setEditId] = useState<string>(), [deleting, setDeleting] = useState<FollowUp>()
  const [leadFilter, setLeadFilter] = useState(Boolean(state.read('lead_id'))), [busy, setBusy] = useState<string>()
  const query = useFollowUps({ page: state.page, page_size: state.size, status: state.read('status'), lead_id: state.read('lead_id') })
  const activeId = editId || state.read('followup'), selected = useFollowUp(activeId || undefined), actions = useFollowUpActions()
  const closeEdit = () => { setEditId(undefined); state.update({ followup: '' }, false) }
  useEffect(() => { if (query.data && !query.loading && state.page > Math.max(1, Math.ceil(query.data.total / state.size))) state.update({ page: Math.max(1, Math.ceil(query.data.total / state.size)) }, false) }, [query.data, query.loading, state.page, state.size])
  async function status(record: FollowUp, next: FollowUpStatus) { setBusy(record.id); try { await actions.update(record.id, { status: next }) } catch { /* Actual backend error is surfaced by the mutation hook. */ } finally { setBusy(undefined) } }
  return <><PageHeader title="Follow-ups" description="Stay thoughtful. Stay in touch. Keep opportunities moving." actions={<><RefreshButton loading={query.loading} onClick={() => void query.refetch()} /><Button variant="primary" onClick={() => state.update({ new: '1' }, false)}><Plus size={16} />Create follow-up</Button></>} />
    <section className="panel management-panel" aria-label="Follow-up management"><div className="management-heading"><h2>Your next conversations <span className="count-pill">{query.data?.total ?? '—'}</span></h2><span className="muted">All due dates and times in IST.</span></div><div className="filter-bar"><div className="status-tabs" role="group" aria-label="Filter follow-up status">{['', ...FOLLOWUP_STATUSES].map(value => <button key={value} className={state.read('status') === value ? 'selected' : ''} aria-pressed={state.read('status') === value} onClick={() => state.update({ status: value })}>{value || 'All follow-ups'}</button>)}</div><Button onClick={() => setLeadFilter(!leadFilter)} aria-expanded={leadFilter}>{state.read('lead_id') ? 'Lead filter applied' : 'Filter by lead'}</Button>{state.read('lead_id') && <Button variant="ghost" onClick={() => state.update({ lead_id: '' })}>Clear lead filter</Button>}</div>
      {leadFilter && <div className="expanded-filter"><LeadPicker label="Filter by customer" value={state.read('lead_id')} onChange={lead_id => state.update({ lead_id })} /></div>}
      {query.error && <ErrorState message={query.error} onRetry={() => void query.refetch()} />}
      {query.loading && !query.data ? <Skeleton /> : query.data && (query.data.items.length ? <div className="table-wrap"><table className="data-table"><thead><tr><th>Follow-up</th><th>Customer</th><th>Due date</th><th>Status</th><th className="actions-heading">Actions</th></tr></thead><tbody>{query.data.items.map(item => {
        const overdue = item.status === 'Pending' && new Date(item.due_date).getTime() < Date.now()
        return <tr key={item.id}><td data-label="Follow-up"><div className="cell-stack"><button className="record-name text-button" onClick={() => setEditId(item.id)}>{item.title}</button>{item.notes && <small className="truncate-note">{item.notes}</small>}</div></td><td data-label="Customer"><LeadName id={item.lead_id} /></td><td data-label="Due date"><div className="cell-stack"><span className={overdue ? 'overdue' : ''}>{dateLabel(item.due_date)}{overdue && <small className="overdue-label">Overdue</small>}</span><small>{timeLabel(item.due_date)} IST</small></div></td><td data-label="Status"><Badge status={item.status} /></td><td data-label="Actions"><div className="row-actions">{item.status === 'Pending' && <><button className="icon-button complete-action" disabled={busy === item.id} aria-label={'Complete ' + item.title} onClick={() => void status(item, 'Completed')}><Check size={18} /></button><button className="icon-button" disabled={busy === item.id} aria-label={'Cancel ' + item.title} onClick={() => void status(item, 'Cancelled')}><X size={17} /></button></>}<button className="icon-button" aria-label={'Edit ' + item.title} onClick={() => setEditId(item.id)}><Pencil size={15} /></button><button className="icon-button danger-icon" aria-label={'Delete ' + item.title} onClick={() => setDeleting(item)}><Trash2 size={15} /></button></div></td></tr>
      })}</tbody></table></div> : <EmptyState icon={CircleCheck} title={state.read('status') || state.read('lead_id') ? 'No follow-ups match this view' : 'Good relationships start with follow-through'} description="Create a follow-up to make the next conversation count." action={<Button variant="primary" onClick={() => state.update({ new: '1' }, false)}><Plus size={16} />Create follow-up</Button>} />)}
      {query.data && <Pagination total={query.data.total} page={state.page} size={state.size} onPage={page => state.update({ page }, false)} onSize={page_size => state.update({ page_size })} />}
    </section>
    {state.read('new') === '1' && <FollowUpForm initialLead={state.read('lead_id')} onClose={() => state.update({ new: '' }, false)} />}
    {activeId && (selected.data ? <FollowUpForm key={activeId} record={selected.data} onClose={closeEdit} /> : <Dialog title="Edit follow-up" onClose={closeEdit}>{selected.error ? <ErrorState message={selected.error} onRetry={() => void selected.refetch()} /> : <Skeleton rows={3} />}</Dialog>)}
    {deleting && <ConfirmDelete label={deleting.title} remove={() => actions.remove(deleting.id)} onClose={() => setDeleting(undefined)} />}
  </>
}
