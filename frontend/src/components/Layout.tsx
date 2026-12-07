import { Atom, BarChart3, BookOpen, FileText, FlaskConical, Home, Network, Search } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { useApi } from '../api'
import { Notice } from './ui'

const NAV = [
  { to: '/', label: 'Overview', icon: Home },
  { to: '/interaction', label: 'Interaction Explorer', icon: Search },
  { to: '/compounds', label: 'Compound Explorer', icon: Atom },
  { to: '/graph', label: 'Knowledge Graph', icon: Network },
  { to: '/evidence', label: 'Evidence Explorer', icon: BookOpen },
  { to: '/models', label: 'Model Lab', icon: BarChart3 },
  { to: '/formulations', label: 'Formulation Lab', icon: FlaskConical },
  { to: '/reports', label: 'Research Reports', icon: FileText },
]

export default function Layout() {
  const health = useApi('/health')
  const source = health.data?.data_source as string | undefined
  return (
    <div className="flex min-h-screen flex-col">
      <Notice />
      <div className="flex flex-1">
        <aside className="w-60 shrink-0 border-r border-line bg-forest-50 p-4">
          <div className="mb-6">
            <div className="text-lg font-semibold leading-tight text-forest-800">Ayurveda Research Lab</div>
            <div className="text-xs text-muted">Explainable Herb–Drug Interaction Research</div>
          </div>
          <nav className="space-y-1" aria-label="Main">
            {NAV.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} end={to === '/'}
                className={({ isActive }) => `flex items-center gap-2 rounded-md px-2.5 py-2 text-sm ${isActive ? 'bg-forest-700 text-white' : 'text-forest-800 hover:bg-forest-100'}`}>
                <Icon className="h-4 w-4" aria-hidden />{label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-8 rounded-md border border-line bg-white p-2 text-xs text-muted">
            <div className="font-medium text-ink">Data source</div>
            {source === 'opendata_fallback' ? 'Open-data fallback (not IMPPAT)' : source === 'imppat' ? 'IMPPAT 2.0 + SwissADME' : source === 'none' ? 'No data built' : 'Checking…'}
            <div className="mt-1">Local only · 127.0.0.1</div>
          </div>
        </aside>
        <main className="min-w-0 flex-1 p-6"><Outlet /></main>
      </div>
    </div>
  )
}
