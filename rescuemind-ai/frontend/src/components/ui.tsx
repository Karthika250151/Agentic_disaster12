import { AlertOctagon, AlertTriangle, CheckCircle2, CircleAlert, Loader2 } from 'lucide-react'
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from 'react'
import { useLang } from '../services/i18n'
import type { Level } from '../types'

export function Card({ title, children, actions }: { title?: string; children: ReactNode; actions?: ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-card p-4 shadow-lg shadow-black/20" aria-label={title}>
      {(title || actions) && <header className="mb-3 flex items-center justify-between gap-2">{title && <h2 className="text-base font-semibold">{title}</h2>}{actions}</header>}
      {children}
    </section>
  )
}

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return <div className="mb-5"><h1 className="text-2xl font-semibold tracking-tight">{title}</h1>{subtitle && <p className="mt-1 max-w-2xl text-sm text-mute">{subtitle}</p>}</div>
}

const LV: Record<Level, { cls: string; Icon: typeof CheckCircle2 }> = {
  LOW: { cls: 'text-risk-low border-risk-low', Icon: CheckCircle2 },
  MODERATE: { cls: 'text-risk-moderate border-risk-moderate', Icon: CircleAlert },
  HIGH: { cls: 'text-risk-high border-risk-high', Icon: AlertTriangle },
  CRITICAL: { cls: 'text-risk-critical border-risk-critical', Icon: AlertOctagon },
}
/** Risk is conveyed by icon + text label as well as colour. */
export function RiskBadge({ level }: { level: Level }) {
  const { t } = useLang()
  const { cls, Icon } = LV[level]
  return <span className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-semibold ${cls}`}><Icon size={14} aria-hidden />{t.level[level]}</span>
}

export function DataLabel({ label }: { label: string }) {
  const real = label === 'real'
  return <span className={`rounded border px-1.5 py-0.5 text-xs ${real ? 'border-risk-low text-risk-low' : 'border-cyan text-cyan'}`}>{label.replace('_', ' ')}</span>
}

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return <div role="status" className="flex items-center gap-2 text-sm text-mute"><Loader2 className="animate-spin" size={16} aria-hidden />{label}…</div>
}
export function ErrorBox({ message }: { message: string | null }) {
  return message ? <div role="alert" className="rounded border border-risk-critical bg-risk-critical/10 p-3 text-sm">{message}</div> : null
}
export function Empty({ children }: { children: ReactNode }) {
  return <p className="rounded border border-dashed border-line p-4 text-sm text-mute">{children}</p>
}

export function Button({ variant = 'primary', ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'ghost' | 'danger' }) {
  const v = { primary: 'bg-accent text-bg hover:bg-accent/90', ghost: 'border border-line hover:bg-panel', danger: 'bg-risk-critical text-white hover:bg-risk-critical/90' }[variant]
  return <button {...p} className={`inline-flex min-h-[40px] items-center gap-2 rounded px-4 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-50 ${v} ${p.className ?? ''}`} />
}

const inputCls = 'min-h-[40px] w-full rounded border border-line bg-panel px-3 text-sm placeholder:text-mute'
export function Field({ label, hint, ...p }: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return <label className="block text-sm"><span className="mb-1 block text-mute">{label}</span><input {...p} className={inputCls} />{hint && <span className="mt-1 block text-xs text-mute">{hint}</span>}</label>
}
export function Select({ label, children, ...p }: SelectHTMLAttributes<HTMLSelectElement> & { label: string }) {
  return <label className="block text-sm"><span className="mb-1 block text-mute">{label}</span><select {...p} className={inputCls}>{children}</select></label>
}
export function TextArea({ label, ...p }: React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label: string }) {
  return <label className="block text-sm"><span className="mb-1 block text-mute">{label}</span><textarea {...p} className={`${inputCls} py-2`} rows={3} /></label>
}

export function Table({ caption, head, rows }: { caption: string; head: string[]; rows: ReactNode[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead><tr className="border-b border-line text-mute">{head.map((h) => <th key={h} scope="col" className="px-2 py-2 font-medium">{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i} className="border-b border-line/60">{r.map((c, j) => <td key={j} className="px-2 py-2 align-top">{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  )
}
export const Stat = ({ label, value }: { label: string; value: ReactNode }) => (
  <div><div className="text-xs text-mute">{label}</div><div className="text-2xl font-semibold tabular-nums">{value}</div></div>
)
