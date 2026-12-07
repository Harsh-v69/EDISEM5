import { Download } from 'lucide-react'
import { useState } from 'react'
import { qs, useApi } from '../api'
import { Card, PageHeader, SearchPick } from '../components/ui'
import { usePair } from '../hooks'

const A = ({ href, children }: { href: string; children: string }) => (
  <a href={href} className="inline-flex items-center gap-1 rounded border border-line bg-white px-3 py-1.5 text-sm hover:bg-forest-50"><Download className="h-4 w-4" />{children}</a>
)

export default function Reports() {
  const pair = usePair()
  const [, force] = useState(0)
  const health = useApi('/health')
  const ready = pair.herb && pair.drug
  return (
    <div onClick={() => force(0)}>
      <PageHeader title="Research Reports" subtitle="Exports contain derived results only (scores, metrics, evidence), never the source tables." />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Pair report" note="PDF includes the five concepts, evidence provenance, missing information, limitations, methodology and version information.">
          <div className="grid gap-3 md:grid-cols-2"><SearchPick label="Herb" options={pair.herbOpts} value={pair.herb} onChange={pair.setHerb} /><SearchPick label="Drug" options={pair.drugOpts} value={pair.drug} onChange={pair.setDrug} /></div>
          <div className="mt-3 flex gap-2">
            {ready ? <><A href={`/api/reports/pair.pdf?${qs({ herb: pair.herb, drug: pair.drug })}`}>PDF report</A><A href={`/api/reports/pair.csv?${qs({ herb: pair.herb, drug: pair.drug })}`}>CSV</A></> : <span className="text-sm text-muted">Choose a herb and a drug.</span>}
          </div>
        </Card>
        <Card title="Project exports">
          <div className="flex flex-wrap gap-2"><A href="/api/reports/matrix.csv">Herb–drug score matrix</A><A href="/api/reports/models.csv">Model metrics</A><A href="/api/reports/evidence.csv">Gold evidence set</A></div>
          <p className="mt-3 text-xs text-muted">Every file starts with the research notice, the data source and the licence note.</p>
        </Card>
      </div>
      <Card title="Methodology summary" className="mt-4">
        <dl className="space-y-1 text-sm">
          <div><b>Mechanistic score</b> M = #label 1 / #label 0 or 1; unavailable, not zero, when nothing is labelled.</div>
          <div><b>Research risk</b> R = (1/|C|) Σ p(c, D), p = out-of-fold Random Forest probability of the rule label.</div>
          <div><b>Percentile</b> share of the 20 herbs with R ≤ this herb's R for the drug.</div>
          <div><b>Formulation</b> R(F, D) = Σ w_h R(h, D), minimised within share bounds.</div>
        </dl>
      </Card>
      <Card title="Versions" className="mt-4">
        <p className="text-sm">App {health.data?.version} · commit {health.data?.commit ?? 'n/a'} · data source: {health.data?.data_source}</p>
      </Card>
    </div>
  )
}
