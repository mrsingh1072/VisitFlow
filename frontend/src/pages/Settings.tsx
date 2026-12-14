import { useState } from 'react'
import { useAuth } from '../auth/AuthProvider'
import { errorMessage, request } from '../api/client'
import { Building2, Check, Copy, KeyRound, LoaderCircle, ShieldCheck, UserRound } from 'lucide-react'
import { Button, Dialog, FormError, PageHeader, Panel } from '../components/common/UI'
import { dateLabel, timeLabel } from '../utils/format'

interface McpTokenResponse {
  token: string
  expires_at: string
  message?: string
}

export default function Settings() {
  const { user } = useAuth()
  const [token, setToken] = useState('')
  const [expiresAt, setExpiresAt] = useState('')
  const [generating, setGenerating] = useState(false)
  const [revoking, setRevoking] = useState(false)
  const [confirmRevoke, setConfirmRevoke] = useState(false)
  const [copied, setCopied] = useState(false)
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState<string | null>(null)

  const busy = generating || revoking

  async function generateToken() {
    setGenerating(true)
    setToken('')
    setExpiresAt('')
    setCopied(false)
    setFeedback('')
    setError(null)
    try {
      const data = await request<McpTokenResponse>('/api/auth/mcp-token', { method: 'POST' })
      setToken(data.token)
      setExpiresAt(data.expires_at)
      setFeedback('New MCP token generated. Copy it now—it will not be shown again.')
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setGenerating(false)
    }
  }

  async function revokeToken() {
    setRevoking(true)
    setError(null)
    try {
      await request('/api/auth/mcp-token', { method: 'DELETE' })
      setToken('')
      setExpiresAt('')
      setCopied(false)
      setConfirmRevoke(false)
      setFeedback('MCP access revoked.')
    } catch (failure) {
      setError(errorMessage(failure))
      setConfirmRevoke(false)
    } finally {
      setRevoking(false)
    }
  }

  async function copyToken() {
    if (!token) return
    setError(null)
    try {
      await navigator.clipboard.writeText(token)
      setCopied(true)
      setFeedback('Token copied to clipboard. Store it privately.')
    } catch {
      setError('Unable to copy automatically. Please select and copy the token manually.')
    }
  }

  return (
    <>
      <PageHeader eyebrow="" title="Settings" description="A simple home for your account, application details, and Claude / MCP access." />
      <div className="settings-grid">
        <Panel title="Workspace profile" description="Your account and private workspace.">
          <div className="settings-profile">
            <span className="profile-large"><UserRound size={28} strokeWidth={1.4} /></span>
            <div>
              <h3>{user?.name}</h3>
              <p>{user?.email}</p>
            </div>
            <span className="subtle-tag">Signed in</span>
          </div>
          <div className="settings-note">
            <ShieldCheck size={18} />
            <p>Your leads, visits, and follow-ups belong to your account. Logging out ends your web sessions. To disconnect Claude, use Revoke Token below.</p>
          </div>
        </Panel>

        <Panel title="Application" description="Built for the way property relationships grow.">
          <div className="application-brand">
            <span className="brand-mark"><Building2 size={24} /></span>
            <div>
              <strong>VisitFlow</strong>
              <p>Every Lead. Every Visit. Every Opportunity.</p>
            </div>
          </div>
          <dl className="settings-list">
            <div><dt>Frontend version</dt><dd>1.0.0</dd></div>
            <div><dt>Environment</dt><dd>{import.meta.env.MODE === 'production' ? 'Production build' : 'Development'}</dd></div>
            <div><dt>Display timezone</dt><dd>India Standard Time (IST)</dd></div>
            <div><dt>Data storage</dt><dd>Configured backend database</dd></div>
          </dl>
        </Panel>

        <Panel
          title="Claude / MCP Integration"
          description="Connect Claude Desktop or another MCP client to your VisitFlow account."
          className="connection-panel"
        >
          <div className="settings-note" style={{ marginTop: 20 }}>
            <KeyRound size={18} />
            <p>
              This token is a private credential used by Claude to access your VisitFlow account&apos;s leads, site visits, and follow-ups.
              Generating a new token replaces any previous MCP token. Store it only in your private MCP configuration—never commit it or paste it into a chat.
            </p>
          </div>

          <div style={{ padding: '0 23px 23px' }}>
            <div className="page-actions">
              <Button variant="primary" disabled={busy} onClick={() => void generateToken()}>
                {generating && <LoaderCircle size={15} className="spin" />}
                {generating ? 'Generating…' : 'Generate MCP Token'}
              </Button>
              <Button variant="secondary" disabled={busy} onClick={() => { setError(null); setConfirmRevoke(true) }}>
                Revoke Token
              </Button>
            </div>

            {token && (
              <div style={{ marginTop: 18 }}>
                <p className="field-hint">
                  Copy this token now. For your security, it is shown only once and is never saved in browser storage.
                </p>
                <code className="mcp-token-value">{token}</code>
                <div className="page-actions" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
                  <Button onClick={() => void copyToken()}>
                    {copied ? <Check size={15} /> : <Copy size={15} />}
                    {copied ? 'Copied' : 'Copy token'}
                  </Button>
                  {expiresAt && (
                    <span className="field-hint">
                      Expires {dateLabel(expiresAt)} · {timeLabel(expiresAt)} IST (use Revoke Token to disconnect Claude)
                    </span>
                  )}
                </div>
              </div>
            )}

            <FormError message={error} />
            {feedback && <p role="status" className="field-hint" style={{ marginTop: 12 }}>{feedback}</p>}
          </div>
        </Panel>
      </div>

      {confirmRevoke && (
        <Dialog
          title="Revoke MCP token?"
          description="Any Claude Desktop or MCP client using your current token will lose access immediately."
          onClose={() => setConfirmRevoke(false)}
          busy={revoking}
        >
          <div className="dialog-body">
            <p className="muted" style={{ fontSize: 12, lineHeight: 1.7 }}>
              You can generate a new token at any time if you want to reconnect Claude later.
            </p>
          </div>
          <div className="form-footer">
            <Button onClick={() => setConfirmRevoke(false)} disabled={revoking}>Keep token</Button>
            <Button variant="danger" onClick={() => void revokeToken()} disabled={revoking}>
              {revoking && <LoaderCircle size={15} className="spin" />}
              {revoking ? 'Revoking…' : 'Revoke token'}
            </Button>
          </div>
        </Dialog>
      )}
    </>
  )
}
