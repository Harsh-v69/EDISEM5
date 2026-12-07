import { useState } from 'react'
import { Link } from 'react-router-dom'
import { num, qs, useApi } from '../api'
import { Badge, Bar, Card, ErrorBox, Loading, PageHeader, SearchPick, Td, Th } from '../components/ui'
import { usePair } from '../hooks'

type Row = { compound_id: string; name: string; label: number | null; label_name: string; shared_enzymes: string[]; p: number | null; contribution: number | null; identifiers: { inchikey: string | null; pubchem_cid: string | null; chembl_id: string | null; smiles: string | null } }

export default function CompoundExplorer() {
  const pair = usePair()
  const [sel, setSel] = useState<string>('')
  const [filter, setFilter] = useState('')
  const list = useApi(pair.herb ? `/herbs/${pair.herb}/compounds${pair.drug ? `?${qs({ drug: pair.drug })}` : ''}` : null)
  const detail = useApi(sel ? `/compounds/${encodeURIComponent(sel).replace(/%3A/g, ':')}` : null)
  const rows: Row[] = (list.data?.items ?? []).filter((r: Row) => r.name.toLowerCase().includes(filter.toLowerCase()))
  const maxC = Math.max(...rows.map((r) => r.contribution ?? 0), 1e-9)
  return (
    <div>
      <PageHeader title="Compound Explorer" subtitle="Compounds of a herb with identifiers, structures, enzyme predictions and each compound's contribution to the herb score." />
      <Card>
        <div className="grid gap-3 md:grid-cols-3">
          <SearchPick label="Herb" options={pair.herbOpts} value={pair.herb} onChange={(v) => { pair.setHerb(v); setSel('') }} />
          <SearchPick label="Drug (optional)" options={pair.drugOpts} value={pair.drug} onChange={pair.setDrug} />
          <label className="block text-sm"><span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted">Filter by name</span>
            <input value={filter} onChange={(e) => setFilter(e.target.value)} className="w-full rounded-md border border-line bg-white px-2 py-1.5 text-sm" placeholder="e.g. piperine" /></label>
        </div>
      </Card>
      {!pair.herb && <p className="mt-6 text-sm text-muted">Choose a herb to list its compounds.</p>}
      {list.loading && <Loading what="Loading compounds" />}
      {list.error && <div className="mt-4"><ErrorBox error={list.error} /></div>}
      {list.data && (
        <div className="mt-4 grid gap-4 xl:grid-cols-[1fr_22rem]">
          <Card title={`${rows.length} compounds`} note={pair.drug ? 'Contribution = p(c, D) / |C(H)|, the compound’s share of the herb research risk.' : 'Choose a drug to see labels, p and contributions.'}>
            <div className="max-h-[34rem] overflow-auto">
              <table className="w-full"><thead className="sticky top-0 bg-white"><tr><Th>Compound</Th>{pair.drug && <><Th>Label</Th><Th>p</Th><Th>Contribution</Th></>}</tr></thead>
                <tbody>{rows.slice(0, 300).map((r) => (
                  <tr key={r.compound_id} onClick={() => setSel(r.compound_id)} className={`cursor-pointer hover:bg-forest-50 ${sel === r.compound_id ? 'bg-forest-50' : ''}`}>
                    <Td className="max-w-xs break-words">{r.name}</Td>
                    {pair.drug && <><Td><Badge tone={r.label === 1 ? 'rose' : r.label === 0 ? 'green' : 'neutral'}>{r.label_name}</Badge></Td><Td>{num(r.p)}</Td><Td><Bar value={r.contribution ?? 0} max={maxC} /></Td></>}
                  </tr>))}</tbody></table>
            </div>
          </Card>
          <Card title="Selected compound">
            {!sel && <p className="text-sm text-muted">Click a compound.</p>}
            {detail.loading && <Loading />}
            {detail.error && <ErrorBox error={detail.error} />}
            {detail.data && (
              <div className="space-y-2 text-sm">
                <div className="font-medium break-words">{detail.data.name}</div>
                {detail.data.has_structure ? <img alt={`Structure of ${detail.data.name}`} className="rounded border border-line bg-white" src={`/api/compounds/${detail.data.compound_id}/structure.svg`} />
                  : <p className="text-xs text-muted">No molecular structure available for this compound.</p>}
                <dl className="grid grid-cols-[6rem_1fr] gap-1 text-xs">
                  <dt className="text-muted">InChIKey</dt><dd className="break-all">{detail.data.identifiers.inchikey ?? 'unavailable'}</dd>
                  <dt className="text-muted">PubChem CID</dt><dd>{detail.data.identifiers.pubchem_cid ?? 'unavailable'}</dd>
                  <dt className="text-muted">SMILES</dt><dd className="break-all">{detail.data.identifiers.smiles ?? 'unavailable'}</dd>
                  <dt className="text-muted">Predicted CYP inhibition</dt><dd>{detail.data.predicted_cyp_inhibition.join(', ') || 'none predicted'}</dd>
                  <dt className="text-muted">Target links</dt><dd>{detail.data.n_targets === 0 ? 'none stored in this build' : detail.data.n_targets}</dd>
                  <dt className="text-muted">In herbs</dt><dd>{detail.data.herbs.map((h: { herb: string }) => h.herb).join(', ')}</dd>
                </dl>
                <Link className="inline-block text-xs text-forest-700 underline" to={`/graph?center=${encodeURIComponent(detail.data.compound_id)}`}>Show neighbours in graph</Link>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
