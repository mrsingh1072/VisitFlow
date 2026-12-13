import { useAuth } from '../auth/AuthProvider'
import { Building2, ShieldCheck, UserRound } from 'lucide-react'
import { PageHeader, Panel } from '../components/common/UI'

export default function Settings() {
  const { user } = useAuth()
  return (
    <>
      <PageHeader eyebrow="" title="Settings" description="A simple home for your account and application details." />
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
            <p>Your leads, visits and follow-ups belong to your account. Logging out revokes your active sessions.</p>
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
      </div>
    </>
  )
}
