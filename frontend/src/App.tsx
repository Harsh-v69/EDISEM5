import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import CompoundExplorer from './pages/CompoundExplorer'
import EvidenceExplorer from './pages/EvidenceExplorer'
import FormulationLab from './pages/FormulationLab'
import InteractionExplorer from './pages/InteractionExplorer'
import KnowledgeGraph from './pages/KnowledgeGraph'
import ModelLab from './pages/ModelLab'
import Overview from './pages/Overview'
import Reports from './pages/Reports'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="interaction" element={<InteractionExplorer />} />
        <Route path="compounds" element={<CompoundExplorer />} />
        <Route path="graph" element={<KnowledgeGraph />} />
        <Route path="evidence" element={<EvidenceExplorer />} />
        <Route path="models" element={<ModelLab />} />
        <Route path="formulations" element={<FormulationLab />} />
        <Route path="reports" element={<Reports />} />
        <Route path="*" element={<div className="p-6">Page not found.</div>} />
      </Route>
    </Routes>
  )
}
