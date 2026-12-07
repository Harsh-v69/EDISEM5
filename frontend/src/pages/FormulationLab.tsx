import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ApiError, num, pct, post, useApi } from '../api'
import type { Json } from '../api'
import { Badge, Card, ErrorBox, PageHeader, Td, Th } from '../components/ui'
import { usePair } from '../hooks'

type Row = { herb_id: string; share: number }

export default function FormulationLab() {
  const pair = usePair()
  const list = useApi('/formulations')
  const [rows, setRows] = useState<Row[]>([{ herb_id: '', share: 1 }, { herb_id: '', share: 1 }])
  const [drugs, setDrugs] = useState<string[]>([])
  const [floor, setFloor] = useState(0.8)
  const [lo, setLo] = useState(0.5)
  const [hi, setHi] = useState(2)
  const [objective, setObjective] = useState('sum')
  const [res, setRes] = useState<Json | null>(null)
  const [err, setErr] = useState<ApiError | null>(null)
  const [busy, setBusy] = useState(false)
  const [modeChoice, setMode] = useState<'saved' | 'custom' | null>(null)
  const [filter, setFilter] = useState('')
  const [formId, setFormId] = useState('')
  const saved = ((list.data?.items ?? []) as Json[])
  const mode = modeChoice ?? (saved.length ? 'saved' : 'custom')
  const chosen = saved.find((f) => f.id === formId)
  const matches = saved.filter((f) => `${f.name} ${f.id}`.toLowerCase().includes(filter.toLowerCase())).slice(0, 300)
  const customHerbs = rows.filter((r) => r.herb_id).map((r) => ({ herb_id: r.herb_id, share: Number(r.share) }))
  const body = mode === 'saved' ? { formulation_id: formId, drugs } : { herbs: customHerbs, drugs }
  const valid = drugs.length >= 1 && (mode === 'saved' ? Boolean(chosen) : customHerbs.length >= 2 && new Set(customHerbs.map((h) => h.herb_id)).size === customHerbs.length)
  const choose = (id: string) => { if (id !== formId) { setFormId(id); setRes(null) } }
  const canOptimise = valid && (mode === 'custom' || Boolean(chosen?.optimisable))
  const run = async (kind: 'analyze' | 'optimize') => {
    setBusy(true); setErr(null)
    try { setRes(await post(`/formulations/${kind}`, kind === 'optimize' ? { ...body, coverage_floor: floor, lower_fraction: lo, upper_multiple: hi, objective } : body)) }
    catch (e) { setErr(e as ApiError); setRes(null) } finally { setBusy(false) }
  }
  const chart = res?.herbs ? (res.herbs as Json[]).map((h) => ({ herb: h.herb, baseline: h.baseline_share ?? h.share, suggested: h.suggested_share })) : []
  const drugChart = res?.risk_before ? Object.keys(res.risk_before).map((d) => ({ drug: d, before: res.risk_before[d], after: res.risk_after[d] })) : []
  return (
    <div>
      <PageHeader title="Formulation Lab" subtitle="Aggregate research risk of a herb mixture and a bounded re-weighting. A risk proxy for research, not a dosage or treatment recommendation." />
      {list.data?.message && <div className="mb-3 rounded-lg border border-amber-line bg-amber-soft p-3 text-sm">{list.data.message}</div>}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="1 · Formulation">
          {saved.length > 0 && (
            <div className="mb-3 flex gap-3 text-sm" role="radiogroup" aria-label="Formulation source">
              <label><input type="radio" name="fsrc" checked={mode === 'saved'} onChange={() => { setMode('saved'); setRes(null) }} /> Saved IMPPAT formulation ({saved.length.toLocaleString()} with a scoped herb)</label>
              <label><input type="radio" name="fsrc" checked={mode === 'custom'} onChange={() => { setMode('custom'); setRes(null) }} /> Compose your own</label>
            </div>)}
          {mode === 'saved' ? (
            <div>
              <input aria-label="Search formulations" placeholder="Search by name or id…" value={filter} onChange={(e) => setFilter(e.target.value)} className="mb-2 w-full rounded border border-line px-2 py-1 text-sm" />
              <select aria-label="Saved formulation" size={8} value={formId} onChange={(e) => choose(e.target.value)}
                onClick={(e) => { const v = (e.target as HTMLOptionElement).value; if (v && (e.target as HTMLElement).tagName === 'OPTION') choose(v) }} className="w-full rounded border border-line px-1 py-1 text-sm">
                {matches.map((f) => <option key={f.id} value={f.id}>{f.name} · {f.n_in_scope} of {f.n_ingredients} ingredients in scope</option>)}
              </select>
              <p className="mt-1 text-xs text-muted">{matches.length === 300 ? 'Showing the first 300 matches; refine the search.' : `${matches.length} matches.`} {chosen && `${chosen.id}: ${chosen.n_in_scope} of ${chosen.n_ingredients} ingredients are scoped herbs; the rest keep their share and are not scored.`}</p>
              {chosen && !chosen.optimisable && <p className="mt-1 text-xs text-muted">Only one ingredient is in scope, so re-weighting is not possible.</p>}
              <p className="mt-2 text-xs text-muted">Shares assume equal parts per ingredient: IMPPAT records list ingredients, not quantities.</p>
            </div>
          ) : (<>
          {rows.map((r, i) => (
            <div key={i} className="mb-2 flex gap-2">
              <select aria-label={`Herb ${i + 1}`} value={r.herb_id} onChange={(e) => setRows(rows.map((x, j) => j === i ? { ...x, herb_id: e.target.value } : x))} className="min-w-0 flex-1 rounded border border-line px-2 py-1 text-sm">
                <option value="">Select herb…</option>{pair.herbOpts.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}</select>
              <input aria-label={`Share ${i + 1}`} type="number" min={0.01} step={0.1} value={r.share} onChange={(e) => setRows(rows.map((x, j) => j === i ? { ...x, share: Number(e.target.value) } : x))} className="w-20 rounded border border-line px-2 py-1 text-sm" />
              <button className="text-xs text-muted hover:text-ink" onClick={() => setRows(rows.filter((_, j) => j !== i))} disabled={rows.length <= 2}>remove</button>
            </div>))}
          <button className="text-sm text-forest-700 underline" onClick={() => setRows([...rows, { herb_id: '', share: 1 }])}>Add herb</button>
          <p className="mt-2 text-xs text-muted">Proportions are an assumption (equal parts by default): source data has none. The coverage floor needs a saved formulation's therapeutic uses, so it is not applied to composed mixtures.</p>
          </>)}
        </Card>
        <Card title="2 · Patient's drugs and constraints">
          <div className="mb-2 flex max-h-40 flex-wrap gap-1 overflow-auto">{pair.drugOpts.map((o) => (
            <label key={o.id} className={`cursor-pointer rounded border px-1.5 py-0.5 text-xs ${drugs.includes(o.id) ? 'border-forest-700 bg-forest-100' : 'border-line bg-white'}`}>
              <input type="checkbox" className="sr-only" checked={drugs.includes(o.id)} onChange={() => setDrugs(drugs.includes(o.id) ? drugs.filter((d) => d !== o.id) : [...drugs, o.id])} />{o.label.split(' (')[0]}</label>))}</div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <label>Objective<select value={objective} onChange={(e) => setObjective(e.target.value)} className="ml-1 rounded border border-line px-1"><option value="sum">total risk</option><option value="max">worst single drug</option></select></label>
            <label>Coverage floor<input type="number" min={0} max={1} step={0.05} value={floor} onChange={(e) => setFloor(Number(e.target.value))} className="ml-1 w-16 rounded border border-line px-1" /></label>
            <label>Lower bound × baseline<input type="number" min={0} max={1} step={0.05} value={lo} onChange={(e) => setLo(Number(e.target.value))} className="ml-1 w-16 rounded border border-line px-1" /></label>
            <label>Upper bound × baseline<input type="number" min={1} max={10} step={0.5} value={hi} onChange={(e) => setHi(Number(e.target.value))} className="ml-1 w-16 rounded border border-line px-1" /></label>
          </div>
          <div className="mt-3 flex gap-2">
            <button disabled={!valid || busy} onClick={() => run('analyze')} className="rounded bg-forest-700 px-3 py-1.5 text-sm text-white disabled:opacity-40">Analyse risk</button>
            <button disabled={!canOptimise || busy} onClick={() => run('optimize')} className="rounded border border-forest-700 px-3 py-1.5 text-sm text-forest-800 disabled:opacity-40">Re-weight to lower risk</button>
          </div>
          {!valid && <p className="mt-2 text-xs text-muted">{mode === 'saved' ? 'Choose a formulation and at least one drug.' : 'Choose at least two different herbs and at least one drug.'}</p>}
        </Card>
      </div>
      {err && <div className="mt-4"><ErrorBox error={err} /></div>}
      {res && (
        <div className="mt-4 space-y-4">
          <Card title={res.status ? `Result · ${res.status}` : 'Aggregate risk'} note={res.caveat}>
            <p className="font-mono text-xs">risk(F, D) = Σ w_h × risk(h, D)</p>
            {res.constraints && <p className="mt-1 text-xs text-muted">Objective: {res.objective_label}. Bounds {pct(res.constraints.lower_fraction)}–{res.constraints.upper_multiple}× baseline. {res.constraints.coverage_available ? `Coverage floor ${pct(res.constraints.coverage_floor)}.` : <Badge tone="amber">{res.constraints.coverage_note}</Badge>}</p>}
            <div className="mt-3 overflow-x-auto"><table className="w-full"><thead><tr><Th>Herb</Th><Th>Baseline share</Th>{res.herbs[0].suggested_share !== undefined && <><Th>Suggested share</Th><Th>Change</Th></>}{res.drugs.map((d: string) => <Th key={d}>risk · {d}</Th>)}</tr></thead>
              <tbody>{(res.herbs as Json[]).map((h) => <tr key={h.herb}><Td>{h.herb}</Td><Td>{pct(h.baseline_share ?? h.share, 1)}</Td>{h.suggested_share !== undefined && <><Td>{pct(h.suggested_share, 1)}</Td><Td>{(h.change * 100).toFixed(0)}%</Td></>}{res.drugs.map((d: string) => <Td key={d}>{num(h.risk_per_drug[d])}</Td>)}</tr>)}</tbody></table></div>
            {res.aggregate_risk && <p className="mt-2 text-sm">Aggregate: {Object.entries(res.aggregate_risk as Record<string, number>).map(([d, v]) => `${d} ${num(v)}`).join(' · ')}</p>}
            {res.fixed_share > 0 && <p className="mt-1 text-xs text-muted">{pct(res.fixed_share, 1)} of the formulation is ingredients outside the 20 scoped herbs; they contribute no research risk here, which is an absence of data, not evidence of safety.</p>}
            {res.flags?.length > 0 && <div className="mt-2 flex flex-wrap gap-1">{(res.flags as string[]).map((f) => <Badge key={f} tone="amber">{f}</Badge>)}</div>}
          </Card>
          {chart.length > 0 && res.risk_before && (
            <div className="grid gap-4 lg:grid-cols-2">
              <Card title="Shares: baseline vs suggested"><div className="h-60"><ResponsiveContainer><BarChart data={chart}><CartesianGrid stroke="#e7ece7" /><XAxis dataKey="herb" tick={{ fontSize: 10 }} /><YAxis tick={{ fontSize: 10 }} /><Tooltip /><Legend /><Bar dataKey="baseline" fill="#a5bfb0" isAnimationActive={false} /><Bar dataKey="suggested" fill="#2f6b4f" isAnimationActive={false} /></BarChart></ResponsiveContainer></div></Card>
              <Card title="Research risk per drug: before vs after"><div className="h-60"><ResponsiveContainer><BarChart data={drugChart}><CartesianGrid stroke="#e7ece7" /><XAxis dataKey="drug" tick={{ fontSize: 10 }} /><YAxis tick={{ fontSize: 10 }} /><Tooltip /><Legend /><Bar dataKey="before" fill="#a5bfb0" isAnimationActive={false} /><Bar dataKey="after" fill="#3b8a86" isAnimationActive={false} /></BarChart></ResponsiveContainer></div></Card>
            </div>
          )}
          <Card title="Limits of linear aggregation"><ul className="list-disc pl-5 text-xs">
            <li>The score is a weighted average of per-herb research risks; it cannot model herb–herb effects, dose, bioavailability or compound abundance.</li>
            <li>A lower number after re-weighting does not show a formulation is safe, and shares are not clinical dosages.</li>
            <li>Known false alarms propagate: for example ginger is lowered for warfarin although a human trial found no interaction.</li></ul></Card>
        </div>
      )}
    </div>
  )
}
