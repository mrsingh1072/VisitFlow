import { useAuth } from '../../auth/AuthProvider'
import { errorMessage } from '../../api/client'
import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { ArrowUpRight, Building2, CalendarDays, ChevronRight, CircleCheck, LayoutDashboard, Menu, Search, Settings, UserRound, Users, X } from 'lucide-react'
const navigation = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/leads', label: 'Leads', icon: Users },
  { path: '/visits', label: 'Site Visits', icon: CalendarDays },
  { path: '/follow-ups', label: 'Follow-ups', icon: CircleCheck },
  { path: '/settings', label: 'Settings', icon: Settings },
]
function Sidebar({ close }: { close?: () => void }) {
  const { user } = useAuth()
  return <><Link to="/" className="brand" onClick={close}><span className="brand-mark"><Building2 size={23} strokeWidth={1.8} /></span><span>Visit<span className="brand-flow">Flow</span><small>REAL ESTATE, IN SYNC</small></span></Link>
    <div className="workspace-label"><span className="workspace-dot" /><span>Your workspace</span><span className="workspace-tag">PRIVATE</span></div>
    <p className="nav-eyebrow">WORKSPACE</p><nav aria-label="Main navigation" className="main-nav">{navigation.map(({ path, label, icon: Icon }) => <NavLink key={path} to={path} end={path === '/'} onClick={close} className={({ isActive }) => 'nav-item ' + (isActive ? 'active' : '')}><Icon size={19} strokeWidth={1.7} /><span>{label}</span><ChevronRight size={14} className="nav-arrow" /></NavLink>)}</nav>
    <div className="sidebar-bottom"><div className="brand-note"><span className="note-line" /><p>Every lead.<br />Every visit.<br /><strong>Every opportunity.</strong></p><ArrowUpRight size={20} /></div><div className="sidebar-user"><span className="user-icon"><UserRound size={19} /></span><div><strong>{user?.name}</strong><small>{user?.email}</small></div></div></div>
  </>
}
export function AppShell() {
  const { user, logout } = useAuth()
  const [ending, setEnding] = useState(false), [logoutError, setLogoutError] = useState('')
  async function endSession() { setEnding(true); setLogoutError(''); try { await logout() } catch (failure) { setLogoutError(errorMessage(failure)) } finally { setEnding(false) } }
  const [mobile, setMobile] = useState(false), [search, setSearch] = useState('')
  const drawer = useRef<HTMLDialogElement>(null), input = useRef<HTMLInputElement>(null)
  const location = useLocation(), navigate = useNavigate()
  const title = navigation.find(item => item.path === '/' ? location.pathname === '/' : location.pathname.startsWith(item.path))?.label || 'Page not found'
  useEffect(() => { setMobile(false) }, [location.pathname])
  useEffect(() => {
    if (mobile) drawer.current?.showModal(); else drawer.current?.close()
    const previous = document.body.style.overflow
    if (mobile) document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = previous }
  }, [mobile])
  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if (event.key === '/' && !event.ctrlKey && !event.metaKey && !['INPUT', 'TEXTAREA', 'SELECT'].includes((event.target as HTMLElement)?.tagName)) { event.preventDefault(); input.current?.focus() }
    }
    window.addEventListener('keydown', shortcut); return () => window.removeEventListener('keydown', shortcut)
  }, [])
  return <div className="app-shell"><a href="#main-content" className="skip-link">Skip to content</a><aside className="sidebar"><Sidebar /></aside>
    <dialog ref={drawer} className="nav-dialog" aria-label="Mobile navigation" onCancel={event => { event.preventDefault(); setMobile(false) }} onClick={event => { if (event.target === drawer.current && event.clientX > drawer.current.getBoundingClientRect().right) setMobile(false) }}>
      <button className="icon-button drawer-close" aria-label="Close navigation" onClick={() => setMobile(false)}><X size={20} /></button><Sidebar close={() => setMobile(false)} />
    </dialog>
    <div className="app-main"><header className="topbar"><div className="breadcrumb"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMobile(true)}><Menu size={22} /></button><span className="breadcrumb-workspace">Workspace</span><ChevronRight size={14} /><strong>{title}</strong></div>
      <form className="global-search" role="search" onSubmit={event => { event.preventDefault(); navigate('/leads' + (search.trim() ? '?search=' + encodeURIComponent(search.trim()) : '')); setSearch('') }}><Search size={16} /><input ref={input} aria-label="Search leads" placeholder="Search leads…" value={search} onChange={event => setSearch(event.target.value)} maxLength={150} /><kbd>/</kbd></form>
      <div className="topbar-right"><span className="today">{new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' }).format(new Date())}<small>IST</small></span><span className="header-profile" aria-label={user?.name + ", signed in"}><UserRound size={19} /></span><button className="btn btn-ghost logout-button" onClick={() => void endSession()} disabled={ending}>{ending ? "Signing out…" : "Log out"}</button></div>
    </header><main id="main-content" className="page-content" tabIndex={-1}>{logoutError && <p className="form-error" role="alert">{logoutError}</p>}<Outlet /></main><footer className="app-footer"><span>VisitFlow</span><p>A little more clarity. A lot more possibility.</p><small>Every Lead. Every Visit. Every Opportunity.</small></footer></div>
  </div>
}
