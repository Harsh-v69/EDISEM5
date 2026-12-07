import cytoscape from 'cytoscape'
import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, qs, useApi } from '../api'
import type { Json } from '../api'
import { Badge, Card, ErrorBox, Loading, PageHeader, SearchPick } from '../components/ui'
import { usePair } from '../hooks'

const COLOR: Record<string, string> = { Herb: '#2f6b4f', Compound: '#8aa99a', Target: '#3b8a86', Drug: '#b5651d', Evidence: '#7a5c99' }
const EDGE_COLOR: Record<string, string> = { computational_prediction: '#c0504d', experimental_assay_data: '#2f6b4f', curated_database: '#8a8f8c', literature_study: '#7a5c99' }
const CLASS_LABEL: Record<string, string> = { computational_prediction: 'predicted (computational)', experimental_assay_data: 'experimental assay data', curated_database: 'curated database', literature_study: 'literature study' }

export default function KnowledgeGraph() {
  const pair = usePair()
  const [sp, setSp] = useSearchParams()
  const center = sp.get('center') ?? ''
  const [q, setQ] = useState('')
  const [hits, setHits] = useState<Json[]>([])
  const [hide, setHide] = useState<Record<string, boolean>>({})
  const [sel, setSel] = useState<Json | null>(null)
  const box = useRef<HTMLDivElement>(null)
  const cy = useRef<cytoscape.Core | null>(null)
  const path = pair.herb && pair.drug ? `/graph/subgraph?${qs({ herb: pair.herb, drug: pair.drug, max_compounds: 25 })}` : center ? `/graph/subgraph?${qs({ center })}` : null
  const g = useApi(path)

  useEffect(() => {
    if (!box.current || !g.data) return
    cy.current?.destroy()
    cy.current = cytoscape({
      container: box.current,
      elements: [
        ...g.data.nodes.map((n: Json) => ({ data: { ...n } })),
        ...g.data.edges.map((e: Json) => ({ data: { ...e } })),
      ],
      style: [
        { selector: 'node', style: { 'background-color': (el: Json) => COLOR[el.data('type')] ?? '#999', label: 'data(label)', 'font-size': 9, 'text-wrap': 'ellipsis', 'text-max-width': '90px', 'text-valign': 'bottom', 'text-margin-y': 3, width: 22, height: 22 } },
        { selector: 'node[type = "Herb"], node[type = "Drug"]', style: { width: 34, height: 34, 'font-size': 11, 'font-weight': 'bold' } },
        { selector: 'edge', style: { width: 1.5, 'line-color': (el: Json) => EDGE_COLOR[el.data('evidence_class')] ?? '#999', 'target-arrow-color': (el: Json) => EDGE_COLOR[el.data('evidence_class')] ?? '#999', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier', 'line-style': (el: Json) => (el.data('evidence_class') === 'computational_prediction' ? 'dashed' : 'solid') } },
        { selector: ':selected', style: { 'border-width': 3, 'border-color': '#111', 'line-color': '#111', 'target-arrow-color': '#111' } },
        { selector: '.hidden', style: { display: 'none' } },
      ],
      layout: { name: 'cose', animate: false, nodeRepulsion: () => 9000, idealEdgeLength: () => 70 },
    })
    cy.current.on('tap', 'node', (e) => setSel({ kind: 'node', ...e.target.data() }))
    cy.current.on('tap', 'edge', (e) => setSel({ kind: 'edge', ...e.target.data() }))
    setSel(null)
    return () => { cy.current?.destroy(); cy.current = null }
  }, [g.data])

  useEffect(() => {
    cy.current?.nodes().forEach((n) => { n.toggleClass('hidden', !!hide[n.data('type')]) })
  }, [hide, g.data])

  useEffect(() => {
    const c = cy.current
    if (!c) return
    c.nodes().removeStyle('border-width')
    if (q.length >= 2) c.nodes().filter((n) => n.data('label').toLowerCase().includes(q.toLowerCase())).style({ 'border-width': 3, 'border-color': '#d97706' })
  }, [q, g.data])

  const find = async (text: string) => { setQ(text); if (text.length >= 2) { try { setHits((await api(`/graph/search?${qs({ q: text })}`)).items) } catch { setHits([]) } } else setHits([]) }

  return (
    <div>
      <PageHeader title="Knowledge Graph" subtitle="Every edge is a stored relationship. Dashed red edges are computational predictions; solid edges are curated database or literature records." />
      <Card>
        <div className="grid gap-3 md:grid-cols-3">
          <SearchPick label="Herb" options={pair.herbOpts} value={pair.herb} onChange={(v) => { pair.setHerb(v); setSp((p) => { p.delete('center'); return p }) }} />
          <SearchPick label="Drug" options={pair.drugOpts} value={pair.drug} onChange={pair.setDrug} />
          <label className="block text-sm"><span className="mb-1 block text-xs font-medium uppercase tracking-wide text-muted">Search any node</span>
            <input value={q} onChange={(e) => find(e.target.value)} placeholder="compound, enzyme, herb, drug" className="w-full rounded-md border border-line bg-white px-2 py-1.5 text-sm" /></label>
        </div>
        {hits.length > 0 && <div className="mt-2 flex flex-wrap gap-1 text-xs">{hits.map((h) => <button key={h.id} className="rounded border border-line bg-forest-50 px-1.5 py-0.5 hover:bg-forest-100" onClick={() => { setSp((p) => { p.delete('herb'); p.delete('drug'); p.set('center', h.id); return p }); setHits([]) }}>{h.type}: {h.label}</button>)}</div>}
        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs">
          {Object.keys(COLOR).map((t) => <label key={t} className="flex items-center gap-1"><input type="checkbox" checked={!hide[t]} onChange={() => setHide({ ...hide, [t]: !hide[t] })} /><span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: COLOR[t] }} />{t === 'Target' ? 'Enzyme / target' : t === 'Evidence' ? 'Evidence source' : t}</label>)}
          <span className="text-muted">|</span>
          {Object.entries(CLASS_LABEL).map(([k, v]) => <span key={k} className="flex items-center gap-1"><span className="inline-block h-0.5 w-4" style={{ background: EDGE_COLOR[k] }} />{v}</span>)}
        </div>
      </Card>
      {!path && <p className="mt-6 text-sm text-muted">Choose a herb and a drug, or search for a node, to draw the graph.</p>}
      {g.loading && <Loading what="Building graph" />}
      {g.error && <div className="mt-4"><ErrorBox error={g.error} /></div>}
      {g.data && (
        <div className="mt-4 grid gap-4 xl:grid-cols-[1fr_20rem]">
          <Card note={g.data.truncated ? `Showing the top ${g.data.nodes.filter((n: Json) => n.type === 'Compound').length} compounds by research risk of ${g.data.n_compounds_total ?? 'many'}.` : undefined}>
            <div ref={box} data-testid="graph-canvas" className="h-[34rem] w-full rounded border border-line bg-white" />
          </Card>
          <Card title="Inspector">
            {!sel && <p className="text-sm text-muted">Click a node or an edge.</p>}
            {sel?.kind === 'node' && (
              <div className="space-y-1 text-sm"><Badge>{sel.type}</Badge><div className="font-medium break-words">{sel.label}</div><div className="break-all text-xs text-muted">{sel.id}</div>
                {sel.type === 'Evidence' && <><div className="text-xs">{sel.finding}</div><div className="text-xs text-muted">{sel.citation}</div><Badge tone="teal">{String(sel.category).replace(/_/g, ' ')}</Badge></>}
                {sel.p !== undefined && sel.p !== null && <div className="text-xs">research p: {Number(sel.p).toFixed(3)}</div>}</div>)}
            {sel?.kind === 'edge' && (
              <div className="space-y-1 text-sm"><Badge tone={sel.evidence_class === 'computational_prediction' ? 'rose' : 'green'}>{CLASS_LABEL[sel.evidence_class]}</Badge>
                <div className="font-medium">{sel.label}</div><div className="break-all text-xs text-muted">{sel.source} → {sel.target}</div>
                <div className="text-xs"><b>Source:</b> {sel.source_db || 'n/a'}</div></div>)}
          </Card>
        </div>
      )}
    </div>
  )
}
