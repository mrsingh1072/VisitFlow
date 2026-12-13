import { useState } from 'react'
import { useAuth } from '../auth/AuthProvider'
import { request, errorMessage } from '../api/client'
import { Building2, CheckCircle2, CircleAlert, Globe2, RefreshCw, ShieldCheck, UserRound } from 'lucide-react'
import { API_BASE_URL } from '../api/client'
import { useHealth } from '../hooks/useData'
import { Button, ErrorState, PageHeader, Panel } from '../components/common/UI'
export default function Settings() {
  const query = useHealth()
  const { user } = useAuth()
  const [token, setToken] = useState(''), [busy, setBusy] = useState(false), [feedback, setFeedback] = useState(''), [failure, setFailure] = useState('')
  async function access(create: boolean) {
    setBusy(true); setToken(''); setFeedback(''); setFailure('')
    try {
      if (create) { const value = await request<{ token: string }>('/api/auth/mcp-token', { method: 'POST' }); setToken(value.token) }
      else { await request('/api/auth/mcp-token', { method: 'DELETE' }); setFeedback('MCP access revoked.') }
    } catch (error) { setFailure(errorMessage(error)) } finally { setBusy(false) }
  }
  return <><PageHeader title="Settings" description="A simple home for your workspace information." />
    <div className="settings-grid"><Panel title="Workspace profile" description="Your account and private workspace."><div className="settings-profile"><span className="profile-large"><UserRound size={28} strokeWidth={1.4} /></span><div><h3>{user?.name}</h3><p>{user?.email}</p></div><span className="subtle-tag">Signed in</span></div><div className="settings-note"><ShieldCheck size={18} /><p>Your leads, visits and follow-ups belong to your account. Logging out revokes your sessions and MCP tokens.</p></div></Panel>
    <Panel title="Application" description="Built for the way property relationships grow."><div className="application-brand"><span className="brand-mark"><Building2 size={24} /></span><div><strong>VisitFlow</strong><p>Every Lead. Every Visit. Every Opportunity.</p></div></div><dl className="settings-list"><div><dt>Frontend version</dt><dd>1.0.0</dd></div><div><dt>Environment</dt><dd>{import.meta.env.MODE === 'production' ? 'Production build' : 'Development'}</dd></div><div><dt>Display timezone</dt><dd>India Standard Time (IST)</dd></div><div><dt>Data storage</dt><dd>Configured backend database</dd></div></dl></Panel>
    <Panel title="Backend connection" description="The API your workspace reads from and saves to." className="connection-panel" action={<Button onClick={() => void query.refetch()} disabled={query.loading}><RefreshCw size={15} className={query.loading ? 'spin' : ''} />Check connection</Button>}>
      <div className="connection-summary"><span className="connection-icon"><Globe2 size={25} strokeWidth={1.4} /></span><div><span className="field-hint">PUBLIC API ADDRESS</span><code>{API_BASE_URL}</code></div><div className={'connection-status ' + (query.loading ? '' : query.error ? 'offline' : 'online')}>{query.loading ? 'Checking…' : query.error ? <><CircleAlert size={15} />Unavailable</> : query.data?.status === 'ok' ? <><CheckCircle2 size={15} />API available</> : 'Not verified'}</div></div>
      {query.error && <ErrorState compact message={query.error} onRetry={() => void query.refetch()} />}
      <div className="settings-note"><p>The public API address is configured with <code>VITE_API_BASE_URL</code>. The health check confirms that the API is reachable; it does not verify database readiness. Never put passwords or database credentials in public frontend variables.</p></div>
    </Panel><Panel title="Claude & MCP access" description="Give the local MCP server access to your account’s records.">
      <p className="muted">Creating a new token replaces your previous MCP token. Tokens expire after 30 days; logging out revokes them immediately.</p>
      <div className="page-actions"><Button disabled={busy} onClick={() => void access(true)}>Create MCP token</Button><Button disabled={busy} onClick={() => void access(false)}>Revoke MCP access</Button></div>
      {token && <div><p role="status">Copy this token now. It is shown only until you leave this page.</p><code className="mcp-token-value">{token}</code><Button onClick={() => { void navigator.clipboard.writeText(token).then(() => setFeedback('Token copied. Store it privately.')).catch(() => setFailure('Copy the value manually.')) }}>Copy token</Button><p className="field-hint">Set MCP_TOKEN in the backend’s private environment or the local MCP process configuration. Never paste it into a Claude conversation or commit it.</p></div>}
      {failure && <p role="alert" className="form-error">{failure}</p>}{feedback && <p role="status">{feedback}</p>}
    </Panel></div>
  </>
}
