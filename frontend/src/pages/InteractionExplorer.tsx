import { Download } from 'lucide-react'
import { Link } from 'react-router-dom'
import { num, pct, qs, useApi } from '../api'
import { Badge, Bar, Card, ErrorBox, Loading, PageHeader, SearchPick, Td, Th } from '../components/ui'
import { usePair } from '../hooks'

type Comp = { compound_id: string; name: string; label: number | null; label_name: string; shared_enzymes: string[]; p: number | null; contribution: number | null; paths: { enzyme: string; inhibitor_source: string; substrate_source: string }[] }

export default function InteractionExplorer() {
  const pair = usePair()
  const ready = pair.herb && pair.drug
  const a = useApi(ready ? `/interaction/analyze?${qs({ herb: pair.herb, drug: pair.drug })}` : null)
  const d = a.data
  return (
    <div>
      <PageHeader title="Interaction Explorer" subtitle="Pick a herb and a drug. The five concepts below are kept separate on purpose and are never merged into one risk number." />
      <Card>
        <div className="grid gap-3 md:grid-cols-2">
          <SearchPick label="Herb" options={pair.herbOpts} value={pair.herb} onChange={pair.setHerb} />
          <SearchPick label="Drug" options={pair.drugOpts} value={pair.drug} onChange={pair.setDrug} />
        </div>
      </Card>
      {pair.error && <div className="mt-4"><ErrorBox error={pair.error} /></div>}
      {!ready && !pair.loading && <p className="mt-6 text-sm text-muted">Choose a herb and a drug to run the analysis.</p>}
      {a.loading && <Loading what="Analysing" />}
      {a.error && <div className="mt-4"><ErrorBox error={a.error} /></div>}
      {d && (
        <div className="mt-4 space-y-4">
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span className="font-medium">{d.herb.name} ({d.herb.common}) + {d.drug.name}</span>
            <Badge>drug class: {d.drug.cls}</Badge>
            <Badge tone="teal">CYP substrate of: {d.drug.substrate_enzymes.join(', ') || 'none known'}</Badge>
            <span className="ml-auto flex gap-2">
              <a className="inline-flex items-center gap-1 rounded border border-line bg-white px-2 py-1 text-xs hover:bg-forest-50" href={`/api/reports/pair.pdf?${qs({ herb: pair.herb, drug: pair.drug })}`}><Download className="h-3 w-3" />PDF</a>
              <a className="inline-flex items-center gap-1 rounded border border-line bg-white px-2 py-1 text-xs hover:bg-forest-50" href={`/api/reports/pair.csv?${qs({ herb: pair.herb, drug: pair.drug })}`}><Download className="h-3 w-3" />CSV</a>
              <Link className="rounded border border-line bg-white px-2 py-1 text-xs hover:bg-forest-50" to={`/graph?${qs({ herb: pair.herb, drug: pair.drug })}`}>Open in graph</Link>
            </span>
          </div>

          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
            <Card title="1 · Mechanistic score"><div className="text-3xl font-semibold text-forest-800">{d.mechanistic.available ? num(d.mechanistic.value) : 'unavailable'}</div>
              <p className="mt-1 text-xs text-muted">{d.mechanistic.n_positive} positive · {d.mechanistic.n_negative} negative · {d.mechanistic.n_unknown} unknown</p></Card>
            <Card title="2 · Research risk"><div className="text-3xl font-semibold text-forest-800">{num(d.research_risk.value)}</div>
              <p className="mt-1 text-xs text-muted">Model score. <b>Not</b> a probability of a real interaction.</p></Card>
            <Card title="3 · Percentile"><div className="text-3xl font-semibold text-forest-800">{pct(d.percentile.value)}</div>
              <p className="mt-1 text-xs text-muted">Rank {d.percentile.rank} of {d.percentile.n_herbs} herbs for this drug</p></Card>
            <Card title="4 · Evidence"><Badge tone={d.evidence.status === 'interaction_reported' ? 'rose' : d.evidence.status === 'no_interaction_found' ? 'green' : 'neutral'}>{d.evidence.status.replace(/_/g, ' ')}</Badge>
              <p className="mt-2 text-xs text-muted">{d.evidence.records.length} curated record(s){d.evidence.contradictory ? ' · conflicts with the mechanistic score' : ''}</p></Card>
            <Card title="5 · Uncertainty"><div className="text-xl font-semibold text-forest-800">{d.uncertainty.ci95 ? `${num(d.uncertainty.ci95[0])} to ${num(d.uncertainty.ci95[1])}` : 'unavailable'}</div>
              <p className="mt-1 text-xs text-muted">95% bootstrap interval of the herb mean over its compounds. Not clinical confidence.</p></Card>
          </div>

          <Card title="Exact calculation" note="Definitions are fixed by the project; the numbers come from the stored tables.">
            <dl className="grid gap-1 font-mono text-xs md:grid-cols-[10rem_1fr]">
              <dt className="text-muted">Mechanistic</dt><dd>M = #label 1 / #label 0 or 1 → {d.math.mechanistic}</dd>
              <dt className="text-muted">Research risk</dt><dd>R = (1/|C|) Σ p(c, D) → {d.math.research_risk}</dd>
              <dt className="text-muted">Percentile</dt><dd>{d.math.percentile}</dd>
            </dl>
          </Card>

          <Card title={`Compounds (${d.compounds.length})`} note="Sorted by p. Contribution = p / |C(H)|. Unknown labels are excluded from the mechanistic score and never treated as negative.">
            <div className="max-h-[28rem] overflow-auto">
              <table className="w-full"><thead className="sticky top-0 bg-white"><tr><Th>Compound</Th><Th>Label</Th><Th>Enzymes</Th><Th>p</Th><Th>Share of herb risk</Th><Th>Source of inhibition</Th></tr></thead>
                <tbody>{d.compounds.slice(0, 200).map((c: Comp) => (
                  <tr key={c.compound_id}><Td className="max-w-xs break-words">{c.name}</Td>
                    <Td><Badge tone={c.label === 1 ? 'rose' : c.label === 0 ? 'green' : 'neutral'}>{c.label_name}</Badge></Td>
                    <Td>{c.shared_enzymes.join(', ') || '—'}</Td><Td>{num(c.p)}</Td>
                    <Td><Bar value={c.contribution ?? 0} max={Math.max(...d.compounds.map((x: Comp) => x.contribution ?? 0), 1e-9)} /></Td>
                    <Td className="text-xs text-muted">{c.paths[0]?.inhibitor_source ?? '—'}</Td></tr>))}</tbody></table>
            </div>
          </Card>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Evidence and missing information">
              {d.evidence.records.map((e: { pmid: string; citation: string; finding: string; category: string; confidence: string }) => (
                <div key={e.pmid + e.citation} className="mb-2 text-sm"><Badge tone="teal">{e.category.replace(/_/g, ' ')}</Badge> <span className="text-xs text-muted">confidence {e.confidence} · PMID {e.pmid}</span><div>{e.finding}</div><div className="text-xs text-muted">{e.citation}</div></div>))}
              <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-muted">{d.missing_information.map((m: string) => <li key={m}>{m}</li>)}</ul>
            </Card>
            <Card title="Limitations"><ul className="list-disc space-y-1 pl-5 text-xs">{d.limitations.map((m: string) => <li key={m}>{m}</li>)}</ul></Card>
          </div>
        </div>
      )}
    </div>
  )
}
