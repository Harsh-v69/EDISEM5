import { AlertTriangle, Info, Loader2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { ApiError, NOTICE } from '../api'

export function PageHeader({ title, subtitle, children }: { title: string; subtitle?: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-forest-800">{title}</h1>
        {subtitle && <p className="mt-1 max-w-3xl text-sm text-muted">{subtitle}</p>}
      </div>
      {children}
    </div>
  )
}

export function Card({ title, children, className = '', note }: { title?: string; children: ReactNode; className?: string; note?: string }) {
  return (
    <section className={`rounded-lg border border-line bg-white p-4 shadow-[0_1px_2px_rgba(20,40,30,0.04)] ${className}`}>
      {title && <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-forest-700">{title}</h2>}
      {children}
      {note && <p className="mt-2 text-xs text-muted">{note}</p>}
    </section>
  )
}

export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: string }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <div className="text-xs uppercase tracking-wide text-muted">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-forest-800">{value}</div>
      {hint && <div className="mt-1 text-xs text-muted">{hint}</div>}
    </div>
  )
}

export function Notice() {
  return (
    <div role="note" className="flex items-start gap-2 border-b border-amber-line bg-amber-soft px-4 py-2 text-xs text-ink">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden />
      <span>{NOTICE}</span>
    </div>
  )
}

export function Loading({ what = 'Loading' }: { what?: string }) {
  return <div className="flex items-center gap-2 py-6 text-sm text-muted"><Loader2 className="h-4 w-4 animate-spin" />{what}…</div>
}

export function ErrorBox({ error }: { error: ApiError | Error }) {
  const unavailable = error instanceof ApiError && error.code === 'data_unavailable'
  const how = error instanceof ApiError ? (error.detail?.how_to_provide as string | undefined) : undefined
  return (
    <div role="alert" className={`flex items-start gap-2 rounded-lg border p-3 text-sm ${unavailable ? 'border-amber-line bg-amber-soft' : 'border-rose-line bg-rose-soft'}`}>
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      <div>
        <div className="font-medium">{unavailable ? 'Not available on this computer' : 'Something went wrong'}</div>
        <div>{error.message}</div>
        {how && <div className="mt-1 text-xs text-muted">{how}</div>}
      </div>
    </div>
  )
}

export function Badge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'green' | 'amber' | 'rose' | 'teal' }) {
  const t = { neutral: 'bg-forest-50 text-forest-800 border-line', green: 'bg-forest-100 text-forest-800 border-forest-100', amber: 'bg-amber-soft text-amber-900 border-amber-line', rose: 'bg-rose-soft text-rose-900 border-rose-line', teal: 'bg-cyan-50 text-teal-600 border-cyan-100' }[tone]
  return <span className={`inline-block rounded border px-1.5 py-0.5 text-xs ${t}`}>{children}</span>
}

export function Bar({ value, max = 1, tone = 'bg-forest-600' }: { value: number; max?: number; tone?: string }) {
  return <div className="h-1.5 w-24 rounded bg-forest-50"><div className={`h-1.5 rounded ${tone}`} style={{ width: `${Math.min(100, (value / max) * 100)}%` }} /></div>
}

export type Option = { id: string; label: string }

/** Searchable single select: type to filter, then pick from the list. */
export function Combo({ label, options, value, onChange, placeholder }: { label: string; options: Option[]; value: string; onChange: (id: string) => void; placeholder?: string }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)} aria-label={label}
        className="w-full rounded-md border border-line bg-white px-2 py-1.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-1 focus:ring-forest-600">
        <option value="">{placeholder ?? 'Select…'}</option>
        {options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
      </select>
    </label>
  )
}

export function SearchPick({ label, options, value, onChange }: { label: string; options: Option[]; value: string; onChange: (id: string) => void }) {
  const selected = options.find((o) => o.id === value)
  const listId = `dl-${label.replace(/\W/g, '')}`
  return (
    <label className="block text-sm">
      <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted">{label}</span>
      <input list={listId} aria-label={label} defaultValue={selected?.label ?? ''} key={`${value}-${options.length}`}
        placeholder={`Search ${label.toLowerCase()}…`}
        onChange={(e) => { const m = options.find((o) => o.label.toLowerCase() === e.target.value.toLowerCase()); if (m) onChange(m.id) }}
        className="w-full rounded-md border border-line bg-white px-2 py-1.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-1 focus:ring-forest-600" />
      <datalist id={listId}>{options.map((o) => <option key={o.id} value={o.label} />)}</datalist>
    </label>
  )
}

export function Th({ children, className = '' }: { children?: ReactNode; className?: string }) {
  return <th className={`border-b border-line px-2 py-1.5 text-left text-xs font-semibold uppercase tracking-wide text-muted ${className}`}>{children}</th>
}
export function Td({ children, className = '' }: { children?: ReactNode; className?: string }) {
  return <td className={`border-b border-line/60 px-2 py-1.5 align-top text-sm ${className}`}>{children}</td>
}
