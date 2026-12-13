import { useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { useLead, useLeads } from '../../hooks/useData'
import { useDebounce } from '../../hooks/useDebounce'
import { Button } from './UI'
export function LeadPicker({ value, onChange, required = false, label = 'Lead' }: { value: string; onChange: (value: string) => void; required?: boolean; label?: string }) {
  const id = useId()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const debounced = useDebounce(search)
  const result = useLeads({ search: debounced, page, page_size: 50, sort_by: 'name', sort_order: 'asc' })
  const selected = useLead(value || undefined)
  const options = result.data?.items || []
  return <div className="lead-picker"><label htmlFor={id}>{label}{required && <span className="required" aria-hidden="true"> *</span>}</label>
    <div className="input-icon"><Search size={15} /><input aria-label="Search available leads" placeholder="Find a lead by name or phone…" value={search} onChange={event => { setSearch(event.target.value); setPage(1) }} maxLength={150} /></div>
    <select id={id} value={value} required={required} onChange={event => onChange(event.target.value)}>
      <option value="">{required ? 'Select an existing lead' : 'All leads'}</option>
      {selected.data && !options.some(item => item.id === value) && <option value={value}>{selected.data.name} · {selected.data.phone}</option>}
      {options.map(item => <option key={item.id} value={item.id}>{item.name} · {item.phone}</option>)}
    </select>
    {result.loading && <span className="field-hint" role="status">Loading saved leads…</span>}
    {result.error && <div className="field-hint error-text">{result.error} <button type="button" className="text-button" onClick={() => void result.refetch()}>Retry</button></div>}
    {!result.loading && !result.error && result.data?.total === 0 && <p className="field-hint">{search ? 'No matching leads. Try another search.' : <>No saved leads yet. <Link to="/leads?new=1">Create a lead first</Link>.</>}</p>}
    {(result.data?.total || 0) > 50 && <div className="picker-paging"><span>{result.data?.total} matches · Page {page}</span><Button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</Button><Button disabled={page * 50 >= result.data!.total} onClick={() => setPage(page + 1)}>Next</Button></div>}
  </div>
}
export function LeadName({ id }: { id: string }) {
  const result = useLead(id)
  if (result.loading && !result.data) return <span className="skeleton name-placeholder" aria-label="Loading lead" />
  return <Link className="lead-link" to={'/leads/' + id}>{result.data?.name || 'View associated lead'}</Link>
}
