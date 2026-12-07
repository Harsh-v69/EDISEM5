import { useSearchParams } from 'react-router-dom'
import { useApi } from './api'
import type { Option } from './components/ui'

/** Herb/drug option lists plus the current selection, kept in the URL (?herb=&drug=) so views can be shared between pages. */
export function usePair() {
  const [sp, setSp] = useSearchParams()
  const herbs = useApi('/herbs')
  const drugs = useApi('/drugs')
  const herbOpts: Option[] = (herbs.data?.items ?? []).map((h: { id: string; common: string; name: string }) => ({ id: h.id, label: `${h.common || h.name} (${h.name})` }))
  const drugOpts: Option[] = (drugs.data?.items ?? []).map((d: { id: string; name: string; cls: string }) => ({ id: d.id, label: `${d.name} (${d.cls})` }))
  const herb = sp.get('herb') ?? ''
  const drug = sp.get('drug') ?? ''
  const set = (k: 'herb' | 'drug', v: string) => { const n = new URLSearchParams(sp); if (v) n.set(k, v); else n.delete(k); setSp(n, { replace: true }) }
  return { herb, drug, setHerb: (v: string) => set('herb', v), setDrug: (v: string) => set('drug', v), herbOpts, drugOpts, loading: herbs.loading || drugs.loading, error: herbs.error ?? drugs.error }
}
