import { Link } from 'react-router-dom'
import { qs, useApi } from '../api'
import { Badge, Card, ErrorBox, Loading, PageHeader, Td, Th } from '../components/ui'

type Rec = { herb: string; drug: string; herb_id: string; drug_id: string; label: number; mechanism: string; category: string; confidence: string; pmid: string; citation: string; finding: string; verification: string }

export default function EvidenceExplorer() {
  const { data, error, loading } = useApi('/evidence')
  if (loading) return <Loading what="Loading evidence" />
  if (error) return <ErrorBox error={error} />
  return (
    <div>
      <PageHeader title="Evidence Explorer" subtitle="Published findings kept apart from computational scores. Categories are not interchangeable and missing evidence is never read as a negative." />
      <Card title={`Curated literature records (${data.n_records})`} note="Each row was read from the primary record and is pending expert review. Click a pair to see it next to the mechanistic chain.">
        <div className="overflow-x-auto"><table className="w-full"><thead><tr><Th>Pair</Th><Th>Finding</Th><Th>Category</Th><Th>Mechanism</Th><Th>Confidence</Th><Th>Citation</Th></tr></thead>
          <tbody>{(data.records as Rec[]).map((r, i) => (
            <tr key={i}><Td><Link className="text-forest-700 underline" to={`/interaction?${qs({ herb: r.herb_id, drug: r.drug_id })}`}>{r.herb} + {r.drug}</Link>
              <div><Badge tone={r.label ? 'rose' : 'green'}>{r.label ? 'interaction reported' : 'no interaction found'}</Badge></div></Td>
              <Td className="max-w-sm">{r.finding}</Td><Td><Badge tone="teal">{r.category.replace(/_/g, ' ')}</Badge></Td><Td>{r.mechanism}</Td><Td>{r.confidence}</Td>
              <Td className="max-w-xs text-xs">{r.citation}<div className="text-muted">PMID {r.pmid}</div><div className="text-muted">{r.verification}</div></Td></tr>))}</tbody></table></div>
      </Card>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Card title="Evidence categories"><dl className="space-y-2 text-sm">{Object.entries(data.categories as Record<string, string>).map(([k, v]) => <div key={k}><dt><Badge tone="teal">{k.replace(/_/g, ' ')}</Badge></dt><dd className="mt-0.5 text-xs text-muted">{v}</dd></div>)}</dl></Card>
        <Card title="Data sources and licences">
          <table className="w-full"><thead><tr><Th>Source</Th><Th>Files</Th><Th>Licence</Th></tr></thead>
            <tbody>{data.data_sources.map((s: { source: string; files: number; licence: string }) => <tr key={s.source}><Td>{s.source}</Td><Td>{s.files}</Td><Td className="text-xs">{s.licence}</Td></tr>)}</tbody></table>
          <h3 className="mt-3 text-xs font-semibold uppercase text-muted">Gaps</h3>
          <ul className="list-disc pl-5 text-xs">{data.gaps.map((g: string) => <li key={g}>{g}</li>)}</ul>
        </Card>
      </div>
    </div>
  )
}
