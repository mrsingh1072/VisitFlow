import { useEffect, useId, useRef, useState } from 'react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { ArrowLeft, ArrowRight, CircleAlert, Inbox, LoaderCircle, RefreshCw, Trash2, X } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { errorMessage } from '../../api/client'

export function Button({ variant = 'secondary', className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost' | 'danger' }) {
  return <button type="button" {...props} className={'btn btn-' + variant + ' ' + className} />
}
export function Badge({ status }: { status: string }) { return <span className={'badge badge-' + status.toLowerCase()}><span />{status}</span> }
export function Avatar({ name }: { name: string }) {
  const text = name.trim().split(/\s+/).slice(0, 2).map(word => word[0]).join('').toUpperCase()
  return <span className="avatar" aria-hidden="true">{text}</span>
}
export function PageHeader({ title, description, actions, eyebrow = 'YOUR WORKSPACE' }: { title: string; description: string; actions?: ReactNode; eyebrow?: string }) {
  return <div className="page-heading"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1><p className="page-description">{description}</p></div>{actions && <div className="page-actions">{actions}</div>}</div>
}
export function Panel({ title, description, action, children, className = '' }: { title: string; description?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={'panel ' + className}><div className="panel-heading"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>{children}</section>
}
export function EmptyState({ title, description, action, icon: Icon = Inbox, compact = false }: { title: string; description: string; action?: ReactNode; icon?: LucideIcon; compact?: boolean }) {
  return <div className={'empty-state ' + (compact ? 'compact' : '')}><span className="empty-icon"><Icon size={24} strokeWidth={1.5} /></span><h3>{title}</h3><p>{description}</p>{action}</div>
}
export function ErrorState({ message, onRetry, compact = false }: { message: string; onRetry: () => void; compact?: boolean }) {
  return <div className={'error-state ' + (compact ? 'compact' : '')} role="alert"><CircleAlert size={21} /><div><strong>We couldn’t load this data</strong><p>{message}</p></div><Button onClick={onRetry}><RefreshCw size={15} />Try again</Button></div>
}
export function Skeleton({ rows = 5 }: { rows?: number }) {
  return <div className="skeleton-list" role="status" aria-label="Loading data"><span className="sr-only">Loading data…</span>{Array.from({ length: rows }, (_, index) => <div className="skeleton-row" key={index}><span className="skeleton circle" /><span className="skeleton line" /><span className="skeleton short" /></div>)}</div>
}
export function RefreshButton({ loading, onClick }: { loading: boolean; onClick: () => void }) {
  return <Button onClick={onClick} disabled={loading} aria-label="Refresh data" className="refresh-button"><RefreshCw size={16} className={loading ? 'spin' : ''} /><span>Refresh</span></Button>
}
export function Pagination({ total, page, size, onPage, onSize }: { total: number; page: number; size: number; onPage: (page: number) => void; onSize: (size: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / size))
  return <div className="pagination"><p>{total ? (page - 1) * size + 1 : 0}–{Math.min(page * size, total)} of {total} results</p><div><label>Rows <select aria-label="Rows per page" value={size} onChange={event => onSize(Number(event.target.value))}>{[20, 50, 100].map(value => <option key={value}>{value}</option>)}</select></label><Button disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Previous page"><ArrowLeft size={15} /></Button><span className="page-number">{page} / {pages}</span><Button disabled={page >= pages} onClick={() => onPage(page + 1)} aria-label="Next page"><ArrowRight size={15} /></Button></div></div>
}
export function Dialog({ title, description, children, onClose, busy = false, wide = false }: { title: string; description?: string; children: ReactNode; onClose: () => void; busy?: boolean; wide?: boolean }) {
  const reference = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useEffect(() => {
    const dialog = reference.current!
    dialog.showModal()
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { dialog.close(); document.body.style.overflow = previous }
  }, [])
  useEffect(() => { if (busy) reference.current?.focus({ preventScroll: true }) }, [busy])
  return <dialog tabIndex={-1} ref={reference} className={'dialog ' + (wide ? 'wide' : '')} aria-labelledby={titleId}
    onCancel={event => { event.preventDefault(); if (!busy) onClose() }}
    onClick={event => { if (event.target === reference.current && !busy) { const bounds = reference.current.getBoundingClientRect(); if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) onClose() } }}>
    <div className="dialog-heading"><div><h2 id={titleId}>{title}</h2>{description && <p>{description}</p>}</div><button type="button" className="icon-button" aria-label="Close dialog" disabled={busy} onClick={onClose}><X size={20} /></button></div>
    {children}
  </dialog>
}
export function FormError({ message }: { message: string | null }) { return message ? <div className="form-error" role="alert"><CircleAlert size={17} /><span>{message}</span></div> : null }
export function FormFooter({ saving, onCancel, label }: { saving: boolean; onCancel: () => void; label: string }) {
  return <div className="form-footer"><Button disabled={saving} onClick={onCancel}>Cancel</Button><Button variant="primary" type="submit" disabled={saving}>{saving && <LoaderCircle size={16} className="spin" />}{saving ? 'Saving…' : label}</Button></div>
}
export function ConfirmDelete({ label, remove, onClose }: { label: string; remove: () => Promise<void>; onClose: () => void }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  async function confirm() {
    setBusy(true); setError(null)
    try { await remove(); onClose() } catch (failure) { setError(errorMessage(failure)) } finally { setBusy(false) }
  }
  return <Dialog title="Delete this record?" description="This action cannot be undone." onClose={onClose} busy={busy}><div className="dialog-body"><div className="delete-callout"><Trash2 size={23} /><p><strong>{label}</strong> will be permanently deleted.</p></div><FormError message={error} /></div><div className="form-footer"><Button onClick={onClose} disabled={busy}>Keep record</Button><Button variant="danger" onClick={() => void confirm()} disabled={busy}>{busy ? 'Deleting…' : 'Delete record'}</Button></div></Dialog>
}
