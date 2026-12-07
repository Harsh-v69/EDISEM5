import { useEffect, useState } from 'react'
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts'
import { num, qs, useApi } from '../api'
import type { Json, State } from '../api'
import { Badge, Card, ErrorBox, Loading, PageHeader, Td, Th } from '../components/ui'

const SPLITS = ['cold_compound', 'cold_herb', 'cold_drug', 'random_pair']
const pts = (a: number[][]) => a.map(([x, y]) => ({ x, y }))

function Curve({ title, data, xl, yl, diag = false }: { title: string; data: { x: number; y: number }[]; xl: string; yl: string; diag?: boolean }) {
  return (
    <Card title={title}>
      <div className="h-56"><ResponsiveContainer><LineChart data={data} margin={{ left: 0, right: 8, top: 4, bottom: 16 }}>
        <CartesianGrid stroke="#e7ece7" /><XAxis dataKey="x" type="number" domain={[0, 1]} label={{ value: xl, position: 'insideBottom', offset: -8, fontSize: 11 }} tick={{ fontSize: 10 }} />
        <YAxis type="number" domain={[0, 1]} label={{ value: yl, angle: -90, position: 'insideLeft', fontSize: 11 }} tick={{ fontSize: 10 }} />
        {diag && <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} stroke="#aaa" strokeDasharray="4 4" />}
        <Tooltip formatter={(v) => Number(v).toFixed(3)} /><Line dataKey="y" dot={false} stroke="#2f6b4f" strokeWidth={2} isAnimationActive={false} /></LineChart></ResponsiveContainer></div>
    </Card>
  )
}

function ErrTable({ title, q }: { title: string; q: State<Json> }) {
  return (
    <Card title={title}>{q.data
      ? <table className="w-full"><thead><tr><Th>Compound</Th><Th>Drug</Th><Th>p</Th></tr></thead><tbody>{(q.data.items as Json[]).map((r, i) => <tr key={i}><Td className="max-w-xs break-words">{r.compound}</Td><Td>{r.drug}</Td><Td>{num(r.p)}</Td></tr>)}</tbody></table>
      : <p className="text-sm text-muted">—</p>}</Card>
  )
}

export default function ModelLab() {
  const m = useApi('/models/metrics')
  const [split, setSplit] = useState('cold_herb')
  const [model, setModel] = useState('rf')
  const models = ((m.data?.rows ?? []) as Json[]).filter((r) => r.split === split).map((r) => r.model as string)
  useEffect(() => { if (models.length && !models.includes(model)) setModel(models[0]) }, [split, m.data]) // eslint-disable-line react-hooks/exhaustive-deps
  const c = useApi(m.data && models.includes(model) ? `/models/curves?${qs({ split, model })}` : null)
  const fp = useApi(m.data && models.includes(model) ? `/models/errors?${qs({ split, model, kind: 'false_positive', n: 8 })}` : null)
  const fn = useApi(m.data && models.includes(model) ? `/models/errors?${qs({ split, model, kind: 'false_negative', n: 8 })}` : null)
  const gold = useApi(m.data ? '/models/gold' : null)
  const grp = useApi(m.data ? '/models/grouped' : null)
  if (m.loading) return <Loading what="Loading model results" />
  if (m.error) return <div><PageHeader title="Model Lab" /><ErrorBox error={m.error} /></div>
  const d = m.data
  const cd = c.data
  return (
    <div>
      <PageHeader title="Model Lab" subtitle="How well models reproduce the rule-made silver labels on leak-controlled splits. This is not clinical performance." />
      <Card title="Label leakage" note="Computed from the stored evaluation, not hand-written.">
        <p className="text-sm">The silver labels are built from CYP edges. A model that sees those edges can rediscover the rule, so they are masked from the graph the models read. The leakage ablation (RF given the unmasked features) shows how large the inflation would be:</p>
        <ul className="mt-2 list-disc pl-5 text-sm">{(d.findings as Json[]).filter((f) => f.leakage_inflation !== undefined).map((f) => <li key={f.split}>{f.split}: +{num(f.leakage_inflation)} AUROC</li>)}</ul>
      </Card>
      <Card title="Summary (mean over folds)" className="mt-4">
        <div className="overflow-x-auto"><table className="w-full"><thead><tr><Th>Split</Th><Th>Model</Th><Th>AUROC</Th><Th>± std</Th><Th>min–max</Th><Th>AUPRC</Th><Th>P@100</Th><Th>Folds</Th></tr></thead>
          <tbody>{(d.rows as Json[]).map((r) => (
            <tr key={r.split + r.model} className={r.split === split && r.model === model ? 'bg-forest-50' : ''}><Td>{r.split}</Td><Td>{r.model}</Td><Td>{num(r.auroc_mean)}</Td><Td>{num(r.auroc_std)}</Td><Td>{num(r.auroc_min)}–{num(r.auroc_max)}</Td><Td>{num(r.auprc_mean)}</Td><Td>{num(r.p_at_100_mean, 2)}</Td><Td>{r.n_folds}</Td></tr>))}</tbody></table></div>
        <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted">{Object.entries(d.model_info as Record<string, string>).map(([k, v]) => <span key={k}><Badge>{k}</Badge> {v}</span>)}</div>
        <p className="mt-2 text-xs text-muted">Models are compared on identical folds. Differences within about one fold standard deviation are not evidence of a real advantage.</p>
      </Card>

      <Card title="Where the skill comes from" className="mt-4" note={grp.data?.note}>
        {grp.loading && <Loading what="Computing grouped AUROC" />}
        {grp.error && <ErrorBox error={grp.error} />}
        {grp.data && <div className="overflow-x-auto"><table className="w-full"><thead><tr><Th>Split</Th><Th>Model</Th><Th>Within-drug AUROC</Th><Th>Within-compound AUROC</Th></tr></thead>
          <tbody>{(grp.data.rows as Json[]).filter((r) => r.split !== 'random_pair').map((r) => <tr key={r.split + r.model}><Td>{r.split}</Td><Td>{r.model}</Td><Td>{num(r.within_drug_auroc)}</Td><Td>{num(r.within_compound_auroc)}</Td></tr>)}</tbody></table></div>}
      </Card>

      <Card title="Inspect a model" className="mt-4">
        <div className="flex flex-wrap gap-3 text-sm">
          <label>Split <select value={split} onChange={(e) => setSplit(e.target.value)} className="ml-1 rounded border border-line px-1 py-0.5">{SPLITS.map((s) => <option key={s}>{s}</option>)}</select></label>
          <label>Model <select value={model} onChange={(e) => setModel(e.target.value)} className="ml-1 rounded border border-line px-1 py-0.5">{models.map((s) => <option key={s}>{s}</option>)}</select></label>
          <span className="text-muted">{d.split_info[split]}</span>
        </div>
      </Card>
      {c.loading && <Loading what="Computing curves from stored predictions" />}
      {c.error && <div className="mt-4"><ErrorBox error={c.error} /></div>}
      {cd && (
        <>
          <div className="mt-4 grid gap-4 lg:grid-cols-3">
            <Curve title={`ROC (AUROC ${num(cd.auroc)})`} data={pts(cd.roc)} xl="false positive rate" yl="true positive rate" diag />
            <Curve title={`Precision–recall (AUPRC ${num(cd.auprc)})`} data={pts(cd.pr)} xl="recall" yl="precision" />
            <Card title={`Calibration (Brier ${num(cd.brier)}, ECE ${num(cd.ece)})`}>
              <div className="h-56"><ResponsiveContainer><ScatterChart margin={{ left: 0, right: 8, top: 4, bottom: 16 }}><CartesianGrid stroke="#e7ece7" />
                <XAxis dataKey="x" type="number" domain={[0, 1]} name="predicted" tick={{ fontSize: 10 }} label={{ value: 'mean predicted p', position: 'insideBottom', offset: -8, fontSize: 11 }} />
                <YAxis dataKey="y" type="number" domain={[0, 1]} name="observed" tick={{ fontSize: 10 }} label={{ value: 'observed rate', angle: -90, position: 'insideLeft', fontSize: 11 }} />
                <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} stroke="#aaa" strokeDasharray="4 4" /><Tooltip formatter={(v) => Number(v).toFixed(3)} />
                <Scatter data={(cd.calibration as Json[]).map((b) => ({ x: b.mean_predicted, y: b.observed_rate }))} fill="#3b8a86" /></ScatterChart></ResponsiveContainer></div>
            </Card>
          </div>
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <Card title={`Confusion matrix at threshold ${cd.threshold}`} note={`n = ${cd.n.toLocaleString()}, ${cd.n_positive.toLocaleString()} positive. Precision ${num(cd.precision)}, recall ${num(cd.recall)}, F1 ${num(cd.f1)}, false-positive rate ${num(cd.false_positive_rate)}.`}>
              <table className="text-center"><thead><tr><Th /><Th>Predicted 0</Th><Th>Predicted 1</Th></tr></thead>
                <tbody><tr><Th>Actual 0</Th><Td>{cd.confusion.tn.toLocaleString()}</Td><Td className="bg-rose-soft">{cd.confusion.fp.toLocaleString()}</Td></tr>
                  <tr><Th>Actual 1</Th><Td className="bg-rose-soft">{cd.confusion.fn.toLocaleString()}</Td><Td>{cd.confusion.tp.toLocaleString()}</Td></tr></tbody></table>
            </Card>
            <Curve title="Coverage versus error (abstention)" data={pts(cd.selective)} xl="coverage (share of predictions kept)" yl="error among kept" />
          </div>
          <p className="mt-2 text-xs text-muted">{(cd.notes as string[]).join(' ')}</p>
        </>
      )}
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <ErrTable title="False positives (silver label 0, highest p)" q={fp} />
        <ErrTable title="False negatives (silver label 1, lowest p)" q={fn} />
      </div>
      <Card title="Literature gold set (12 pairs)" className="mt-4" note="Qualitative only: 12 pairs with 2 negatives, pending expert review. Model scores come from the cold-herb split (each herb unseen in training), so they differ from the research risk in the Interaction Explorer. Percentiles rank the pair among all scored herb–drug pairs, not among the 20 herbs for one drug. A model reproducing the silver rule inherits its false alarms.">
        {gold.error ? <ErrorBox error={gold.error} /> : gold.data ? (
          <div className="overflow-x-auto"><table className="w-full"><thead><tr><Th>Herb</Th><Th>Drug</Th><Th>Gold</Th><Th>Mechanism</Th><Th>Model</Th><Th>Model pct</Th><Th>Silver pct</Th></tr></thead>
            <tbody>{(gold.data.items as Json[]).map((r, i) => <tr key={i}><Td>{r.herb}</Td><Td>{r.drug}</Td><Td>{r.gold_label}</Td><Td>{r.mechanism}</Td><Td>{r.model}</Td><Td>{num(r.model_percentile, 2)}</Td><Td>{num(r.silver_percentile, 2)}</Td></tr>)}</tbody></table></div>
        ) : <Loading />}
      </Card>
    </div>
  )
}
