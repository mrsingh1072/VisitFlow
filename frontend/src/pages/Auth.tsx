import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { ArrowRight, Building2, Eye, EyeOff, Leaf, LockKeyhole } from 'lucide-react'
import { useAuth } from '../auth/AuthProvider'
import { errorMessage } from '../api/client'

export default function Auth({ register = false }: { register?: boolean }) {
  const { user, loading, error: connectionError, refresh, signIn } = useAuth()
  const location = useLocation()
  const [name, setName] = useState(''), [email, setEmail] = useState(''), [password, setPassword] = useState('')
  const [show, setShow] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState('')
  const intended = location.state?.from
  const destination = typeof intended === 'string' && intended.startsWith('/') && !intended.startsWith('//') ? intended : '/'
  if (user) return <Navigate to={destination} replace />
  async function submit(event: FormEvent) {
    event.preventDefault(); if (busy) return
    setError(''); setBusy(true)
    try { await signIn(email.trim(), password, register ? name.trim() : undefined) }
    catch (failure) { setError(errorMessage(failure)) }
    finally { setBusy(false) }
  }
  return <main className="auth-layout">
    <section className="auth-story" aria-label="Welcome to VisitFlow">
      <Link className="brand" to="/login"><span className="brand-mark"><Building2 size={24} /></span><span>Visit<span className="brand-flow">Flow</span><small>REAL ESTATE, IN SYNC</small></span></Link>
      <div className="auth-story-copy"><span className="auth-eyebrow"><Leaf size={16} />ROOM TO GROW</span><h1>Every lead.<br />Every visit.<br /><em>Every opportunity.</em></h1><p>Keep your relationships, property visits and next conversations together in one thoughtful workspace.</p></div>
      <div className="auth-story-bottom"><span className="auth-line" /><span>A little more clarity.<br />A lot more possibility.</span></div>
      <span className="auth-orbit orbit-one" /><span className="auth-orbit orbit-two" />
    </section>
    <section className="auth-form-side">
      <div className="auth-card"><span className="auth-lock"><LockKeyhole size={23} strokeWidth={1.6} /></span>
        <p className="eyebrow">YOUR WORKSPACE AWAITS</p><h2>{register ? 'Make room for what’s next.' : 'Good to have you back.'}</h2>
        <p className="auth-intro">{register ? 'Create your account to start building better property relationships.' : 'Sign in to pick up your conversations and keep things moving.'}</p>
        {loading ? <p role="status">Checking your session…</p> : connectionError ? <div role="alert" className="form-error">{connectionError}<button className="btn btn-secondary" onClick={() => void refresh()}>Try again</button></div> :
          <form onSubmit={event => void submit(event)}><fieldset disabled={busy}>
            {register && <label>Full name<input name="name" autoComplete="name" required maxLength={150} value={name} onChange={event => setName(event.target.value)} placeholder="Your name" /></label>}
            <label>Email address<input type="email" name="email" autoComplete="email" required maxLength={254} value={email} onChange={event => setEmail(event.target.value)} placeholder="you@example.com" /></label>
            <label>Password<div className="password-field"><input type={show ? 'text' : 'password'} name="password" autoComplete={register ? 'new-password' : 'current-password'} required minLength={12} maxLength={128} value={password} onChange={event => setPassword(event.target.value)} placeholder={register ? 'At least 12 characters' : 'Your password'} /><button type="button" className="icon-button" aria-label={show ? 'Hide password' : 'Show password'} aria-pressed={show} onClick={() => setShow(!show)}>{show ? <EyeOff size={18} /> : <Eye size={18} />}</button></div></label>
            {register && <p className="field-hint">Use 12 or more characters. Your password is stored as a secure hash.</p>}
            {error && <div role="alert" className="form-error">{error}</div>}
            <button className="btn btn-primary auth-submit" type="submit" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}{!busy && <ArrowRight size={17} />}</button>
          </fieldset></form>}
        <p className="auth-switch">{register ? 'Already have an account?' : 'New to VisitFlow?'} <Link to={register ? '/login' : '/register'} state={location.state}>{register ? 'Sign in' : 'Create an account'}</Link></p>
        <p className="auth-footnote"><span className="workspace-dot" />A separate workspace for your account.</p>
      </div><footer className="auth-footer">VisitFlow · Real estate, in sync.</footer>
    </section>
  </main>
}
