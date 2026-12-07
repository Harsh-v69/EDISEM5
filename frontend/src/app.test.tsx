import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, NOTICE, api, num, pct, qs } from './api'
import App from './App'
import { ErrorBox } from './components/ui'

const HERBS = { items: [{ id: 'piper-nigrum', name: 'Piper nigrum', common: 'black pepper', aliases: [], n_compounds: 5 }, { id: 'curcuma-longa', name: 'Curcuma longa', common: 'turmeric', aliases: [], n_compounds: 4 }] }
const DRUGS = { items: [{ id: 'warfarin', name: 'warfarin', cls: 'anticoagulant', substrate_enzymes: ['CYP2C9'] }] }
const OVERVIEW = {
  counts: { herbs: 20, drugs: 35, compounds: null, targets: null, labelled_pairs: null, positive_pairs: null, negative_pairs: null, unlabelled_pairs: null },
  artefacts: { kg: { label: 'Knowledge graph tables', available: false }, gold: { label: 'Literature gold set', available: true } },
  core_data_ready: false, models: { available: false, summary: null }, provenance: { source: 'none', description: 'No knowledge graph has been built on this computer.' },
  limitations: ['Only 20 herbs, 35 drugs and five CYP enzymes are in scope.'],
}

function mockFetch(routes: Record<string, unknown | { status: number; body: unknown }>) {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    const key = Object.keys(routes).find((k) => url.startsWith(`/api${k}`))
    if (!key) return new Response(JSON.stringify({ error: { code: 'not_found', message: 'nope' } }), { status: 404 })
    const r = routes[key] as { status?: number; body?: unknown }
    const status = r && typeof r === 'object' && 'status' in r ? (r.status as number) : 200
    return new Response(JSON.stringify(r && typeof r === 'object' && 'status' in r ? r.body : r), { status })
  }))
}
const at = (path: string) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)

beforeEach(() => mockFetch({ '/herbs': HERBS, '/drugs': DRUGS, '/health': { data_source: 'none', version: '0.1.0' }, '/overview': OVERVIEW }))
afterEach(() => vi.unstubAllGlobals())

describe('shell', () => {
  it('shows the research notice on every page', async () => {
    for (const p of ['/', '/interaction', '/compounds', '/graph', '/evidence', '/models', '/formulations', '/reports']) {
      const { unmount } = at(p)
      expect(screen.getByRole('note')).toHaveTextContent(NOTICE)
      unmount()
    }
  })
  it('navigates between all eight modules', async () => {
    at('/')
    const nav = screen.getByRole('navigation', { name: 'Main' })
    expect(nav.querySelectorAll('a')).toHaveLength(8)
    await userEvent.click(screen.getByRole('link', { name: /Interaction Explorer/ }))
    expect(await screen.findByRole('heading', { name: 'Interaction Explorer' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('link', { name: /Model Lab/ }))
    expect(await screen.findByRole('heading', { name: 'Model Lab' })).toBeInTheDocument()
  })
  it('does not describe the research risk as a clinical probability', async () => {
    mockFetch({ '/herbs': HERBS, '/drugs': DRUGS, '/health': {}, '/interaction/analyze': { status: 503, body: { error: { code: 'data_unavailable', message: 'x', detail: {} } } } })
    at('/interaction?herb=piper-nigrum&drug=warfarin')
    expect(await screen.findByRole('alert')).toHaveTextContent('Not available on this computer')
    expect(document.body.textContent).not.toMatch(/probability of (harm|interaction)(?! )/i)
  })
})

describe('honest states', () => {
  it('overview shows "not built" instead of zeros when data is missing', async () => {
    at('/')
    expect(await screen.findByText('Data provenance')).toBeInTheDocument()
    expect(screen.getAllByText('not built').length).toBeGreaterThanOrEqual(6)
    expect(screen.queryByText('0')).not.toBeInTheDocument()
    expect(screen.getByText('No model evaluation has been run on this computer yet.')).toBeInTheDocument()
  })
  it('unavailable data renders as a distinct, explained state', () => {
    render(<ErrorBox error={new ApiError(503, 'data_unavailable', 'Model results are not available on this computer.', { how_to_provide: 'Run phase4' })} />)
    expect(screen.getByRole('alert')).toHaveTextContent('Run phase4')
  })
  it('formulation lab explains that no formulation records exist and blocks invalid input', async () => {
    mockFetch({ '/herbs': HERBS, '/drugs': DRUGS, '/health': {}, '/formulations': { items: [], source: 'none', custom_allowed: true, message: 'No IMPPAT formulation records are available on this computer.' } })
    at('/formulations')
    expect(await screen.findByText(/No IMPPAT formulation records/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Analyse risk' })).toBeDisabled()
    expect(screen.getByRole('button', { name: /Re-weight/ })).toBeDisabled()
    expect(screen.getByText(/at least two different herbs/)).toBeInTheDocument()
  })
  it('formulation lab offers saved IMPPAT formulations and sends the formulation id', async () => {
    const FORMS = { items: [{ id: 'AFI000593', name: 'Abhaya vati', kind: 'afi', n_ingredients: 6, n_in_scope: 2, optimisable: true }, { id: 'AFI000001', name: 'Single herb mix', kind: 'afi', n_ingredients: 3, n_in_scope: 1, optimisable: false }], source: 'IMPPAT formulations', custom_allowed: true, message: null }
    mockFetch({ '/herbs': HERBS, '/drugs': DRUGS, '/health': {}, '/formulations/analyze': { formulation_id: 'AFI000593', name: 'Abhaya vati', drugs: ['warfarin'], herbs: [{ herb: 'Piper nigrum', share: 0.1667, risk_per_drug: { warfarin: 0.5 } }], aggregate_risk: { warfarin: 0.08 }, fixed_share: 0.667, caveat: 'proxy' }, '/formulations': FORMS })
    at('/formulations')
    const user = userEvent.setup()
    const pick = await screen.findByRole('listbox', { name: 'Saved formulation' })
    await user.selectOptions(pick, 'AFI000001')
    await user.click(await screen.findByText('warfarin'))
    expect(screen.getByRole('button', { name: 'Analyse risk' })).toBeEnabled()
    expect(screen.getByRole('button', { name: /Re-weight/ })).toBeDisabled()
    await user.selectOptions(pick, 'AFI000593')
    await user.click(screen.getByRole('button', { name: 'Analyse risk' }))
    expect(await screen.findByText(/outside the 20 scoped herbs/)).toBeInTheDocument()
    const call = (fetch as unknown as { mock: { calls: [string, RequestInit][] } }).mock.calls.find(([u]) => u.includes('/formulations/analyze'))
    expect(JSON.parse(String(call?.[1].body))).toEqual({ formulation_id: 'AFI000593', drugs: ['warfarin'] })
  })
})

describe('api helpers', () => {
  it('keeps the backend error shape', async () => {
    mockFetch({ '/x': { status: 422, body: { error: { code: 'validation_error', message: 'bad', detail: { errors: [] } } } } })
    await expect(api('/x')).rejects.toMatchObject({ status: 422, code: 'validation_error' })
  })
  it('formats missing values as unavailable, never zero', () => {
    expect(num(null)).toBe('unavailable')
    expect(pct(undefined)).toBe('unavailable')
    expect(num(0)).toBe('0.000')
    expect(qs({ a: 'x y', b: undefined, c: '' })).toBe('a=x%20y')
  })
  it('results page renders the five concepts for a loaded analysis', async () => {
    const A = {
      interaction_id: 'piper-nigrum--warfarin', herb: { id: 'piper-nigrum', name: 'Piper nigrum', common: 'black pepper' }, drug: { id: 'warfarin', name: 'warfarin', cls: 'anticoagulant', substrate_enzymes: ['CYP2C9'], non_substrate_enzymes: [] },
      mechanistic: { value: null, available: false, n_positive: 0, n_negative: 0, n_unknown: 3, n_compounds: 3 }, research_risk: { value: 0.2 }, percentile: { value: 0.5, rank: 10, n_herbs: 20 },
      evidence: { status: 'no_study_in_curated_set', records: [], contradictory: false }, uncertainty: { ci95: null }, math: { mechanistic: 'unavailable', research_risk: 'x', percentile: 'y' },
      compounds: [], missing_information: ['No study'], limitations: ['L1'],
    }
    mockFetch({ '/herbs': HERBS, '/drugs': DRUGS, '/health': {}, '/interaction/analyze': A })
    at('/interaction?herb=piper-nigrum&drug=warfarin')
    await waitFor(() => expect(screen.getByText('1 · Mechanistic score')).toBeInTheDocument())
    expect(screen.getByText('unavailable', { selector: 'div.text-3xl' })).toBeInTheDocument()   // mechanistic blank, not 0
    for (const t of ['2 · Research risk', '3 · Percentile', '4 · Evidence', '5 · Uncertainty']) expect(screen.getByText(t)).toBeInTheDocument()
  })
})
