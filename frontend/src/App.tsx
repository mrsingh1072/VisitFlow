import { Component, lazy, Suspense } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { Link, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { AuthProvider, useAuth } from './auth/AuthProvider'
import Auth from './pages/Auth'
import { AppShell } from './components/layout/AppShell'
import { ToastProvider } from './components/common/ToastProvider'
import { EmptyState, Skeleton } from './components/common/UI'
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Leads = lazy(() => import('./pages/Leads'))
const SiteVisits = lazy(() => import('./pages/SiteVisits'))
const FollowUps = lazy(() => import('./pages/FollowUps'))
const Settings = lazy(() => import('./pages/Settings'))
class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch(_error: Error, _info: ErrorInfo) { /* Recover without exposing application internals. */ }
  render() { return this.state.failed ? <main className="fatal-error"><h1>Something didn’t load correctly</h1><p>Reload the page to try again.</p><button className="btn btn-primary" onClick={() => window.location.reload()}>Reload page</button></main> : this.props.children }
}
function Protected() {
  const { user, loading, error, refresh } = useAuth()
  const location = useLocation()
  if (loading) return <main className="route-loading" role="status"><h1>Opening VisitFlow…</h1><p>Your workspace may take a moment to start on your first visit. We’ll connect automatically.</p></main>
  if (error) return <main className="fatal-error"><h1>We couldn’t check your session</h1><p role="alert">{error}</p><button className="btn btn-primary" onClick={() => void refresh()}>Try again</button></main>
  if (!user) return <Navigate to="/login" state={{ from: location.pathname + location.search }} replace />
  return <ToastProvider key={user.id}><Outlet /></ToastProvider>
}
export default function App() {
  return <ErrorBoundary><AuthProvider><Suspense fallback={<div className="route-loading"><Skeleton rows={6} /></div>}><Routes><Route path="/login" element={<Auth />} /><Route path="/register" element={<Auth register />} /><Route element={<Protected />}><Route element={<AppShell />}>
    <Route index element={<Dashboard />} /><Route path="dashboard" element={<Navigate to="/" replace />} /><Route path="leads" element={<Leads />} /><Route path="leads/:leadId" element={<Leads />} />
    <Route path="visits" element={<SiteVisits />} /><Route path="follow-ups" element={<FollowUps />} /><Route path="settings" element={<Settings />} />
    <Route path="*" element={<EmptyState title="This page has moved off the map" description="Let’s get you back to your workspace." action={<Link className="btn btn-primary" to="/">Back to dashboard</Link>} />} />
  </Route></Route></Routes></Suspense></AuthProvider></ErrorBoundary>
}
