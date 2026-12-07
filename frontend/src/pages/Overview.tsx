import { CheckCircle2, XCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { num, useApi } from '../api'
import { Badge, Card, ErrorBox, Loading, PageHeader, Stat, Td, Th } from '../components/ui'

const fmt = (v: number | null | undefined) => (v === null || v === undefined ? 'not built' : v.toLocaleString())

export default function Overview() {
  const { data, error, loading } = useApi('/overview')
  if (loading) return <Loading what="Loading overview" />
  if (error) return <ErrorBox error={error} />
  const c = data.counts
  const prov = data.provenance
  const rows = (data.models.summary ?? []).filter((r: { split: string }) => r.split !== 'random_pair')
  return (
    <div>
      <PageHeader title="Overview" subtitle="What is in this local research workspace, how it was built, and how far to trust it." />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Herbs" value={fmt(c.herbs)} hint="fixed project scope" />
        <Stat label="Drugs" value={fmt(c.drugs)} hint="fixed project scope" />
        <Stat label="Compounds" value={fmt(c.compounds)} />
        <Stat label="Targets" value={fmt(c.targets)} />
        <Stat label="Labelled pairs" value={fmt(c.labelled_pairs)} hint="compound–drug, label 0 or 1" />
        <Stat label="Positive" value={fmt(c.positive_pairs)} />
        <Stat label="Negative" value={fmt(c.negative_pairs)} />
        <Stat label="Unlabelled" value={fmt(c.unlabelled_pairs)} hint="undetermined, never guessed" />
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <Card title="Data provenance">
          <p className="text-sm"><Badge tone={prov.source === 'opendata_fallback' ? 'amber' : 'green'}>{prov.source}</Badge></p>
          <p className="mt-2 text-sm text-muted">{prov.description}</p>
          {prov.cyp_predictor_cv && (
            <table className="mt-3 w-full"><thead><tr><Th>CYP</Th><Th>Training rows</Th><Th>5-fold AUROC</Th></tr></thead>
              <tbody>{prov.cyp_predictor_cv.map((r: { cyp: string; n_train: number; cv_auroc_mean: number }) => <tr key={r.cyp}><Td>{r.cyp}</Td><Td>{r.n_train.toLocaleString()}</Td><Td>{num(r.cv_auroc_mean)}</Td></tr>)}</tbody></table>
          )}
        </Card>
        <Card title="Dataset status">
          <ul className="space-y-1 text-sm">
            {Object.entries(data.artefacts as Record<string, { label: string; available: boolean }>).map(([k, v]) => (
              <li key={k} className="flex items-center gap-2">
                {v.available ? <CheckCircle2 className="h-4 w-4 text-forest-600" aria-label="available" /> : <XCircle className="h-4 w-4 text-rose-700" aria-label="missing" />}
                {v.label}<span className="text-xs text-muted">{v.available ? 'available' : 'missing'}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card title="Existing model results" className="mt-4" note="Agreement with rule-made silver labels on leak-controlled splits. Not clinical performance. Full detail in Model Lab.">
        {!data.models.available ? <p className="text-sm text-muted">No model evaluation has been run on this computer yet.</p> : (
          <table className="w-full"><thead><tr><Th>Split</Th><Th>Model</Th><Th>AUROC (mean ± std over folds)</Th><Th>AUPRC</Th><Th>Folds</Th></tr></thead>
            <tbody>{rows.map((r: { split: string; model: string; auroc_mean: number; auroc_std: number | null; auprc_mean: number; n_folds: number }) => (
              <tr key={r.split + r.model}><Td>{r.split}</Td><Td>{r.model}</Td><Td>{num(r.auroc_mean)} ± {num(r.auroc_std)}</Td><Td>{num(r.auprc_mean)}</Td><Td>{r.n_folds}</Td></tr>))}</tbody></table>
        )}
        <Link to="/models" className="mt-2 inline-block text-sm text-forest-700 underline">Open Model Lab</Link>
      </Card>

      <Card title="Research limitations" className="mt-4">
        <ul className="list-disc space-y-1 pl-5 text-sm">{data.limitations.map((l: string) => <li key={l}>{l}</li>)}</ul>
      </Card>
    </div>
  )
}
