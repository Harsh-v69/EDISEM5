// Thin typed fetch layer. Every page calls the backend through these helpers; errors keep the backend's {error:{code,message,detail}} shape.
import { useEffect, useState } from 'react'

export class ApiError extends Error {
  code: string
  status: number
  detail: Record<string, unknown>
  constructor(status: number, code: string, message: string, detail: Record<string, unknown> = {}) {
    super(message)
    this.status = status
    this.code = code
    this.detail = detail
  }
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Json = any

export async function api<T = Json>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init)
  if (!res.ok) {
    let body: Json = {}
    try { body = await res.json() } catch { /* not JSON */ }
    const e = body?.error ?? {}
    throw new ApiError(res.status, e.code ?? 'http_error', e.message ?? `Request failed (${res.status})`, e.detail ?? {})
  }
  return res.json() as Promise<T>
}

export const post = <T = Json>(path: string, body: unknown) =>
  api<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const qs = (o: Record<string, string | number | undefined | null>) =>
  Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== '').map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join('&')

export type State<T> = { data: T | null; error: ApiError | null; loading: boolean }

/** Fetch when `path` changes. Pass null to stay idle. */
export function useApi<T = Json>(path: string | null): State<T> {
  const [s, setS] = useState<State<T>>({ data: null, error: null, loading: path !== null })
  useEffect(() => {
    if (path === null) { setS({ data: null, error: null, loading: false }); return }
    let live = true
    setS((p) => ({ ...p, loading: true, error: null }))
    api<T>(path).then(
      (data) => live && setS({ data, error: null, loading: false }),
      (error) => live && setS({ data: null, error, loading: false }),
    )
    return () => { live = false }
  }, [path])
  return s
}

export const NOTICE =
  'Research hypothesis only. Predictions are based on computational and biological evidence and are not clinical interaction probabilities, medical advice or a substitute for professional assessment.'

export const pct = (v: number | null | undefined, d = 0) => (v === null || v === undefined ? 'unavailable' : `${(v * 100).toFixed(d)}%`)
export const num = (v: number | null | undefined, d = 3) => (v === null || v === undefined ? 'unavailable' : v.toFixed(d))
