import { createContext, useContext, useRef, useState, useEffect } from 'react'
import type { ReactNode } from 'react'
import { CheckCircle2, CircleAlert, X } from 'lucide-react'
type Toast = { id: number; message: string; kind: 'success' | 'error' }
const ToastContext = createContext<(message: string, kind?: Toast['kind']) => void>(() => {})
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])
  const sequence = useRef(0)
  const timers = useRef<number[]>([])
  useEffect(() => () => timers.current.forEach(window.clearTimeout), [])
  const notify = (message: string, kind: Toast['kind'] = 'success') => {
    const id = ++sequence.current
    setToasts(current => [...current.slice(-3), { id, message, kind }])
    timers.current.push(window.setTimeout(() => setToasts(current => current.filter(item => item.id !== id)), kind === 'error' ? 9000 : 5000))
  }
  return <ToastContext.Provider value={notify}>{children}<div className="toast-stack" aria-live="polite" aria-relevant="additions">
    {toasts.map(toast => <div key={toast.id} className={'toast ' + toast.kind} role={toast.kind === 'error' ? 'alert' : 'status'}>
      {toast.kind === 'success' ? <CheckCircle2 size={19} /> : <CircleAlert size={19} />}
      <span>{toast.message}</span><button type="button" className="icon-button" aria-label="Dismiss notification" onClick={() => setToasts(current => current.filter(item => item.id !== toast.id))}><X size={15} /></button>
    </div>)}
  </div></ToastContext.Provider>
}
export const useToast = () => useContext(ToastContext)
