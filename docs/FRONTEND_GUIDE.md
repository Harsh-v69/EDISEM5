# Frontend guide

Run (from `frontend/`): `npm install` then `npm run dev` → http://127.0.0.1:5173. Other scripts: `npm run build`, `npm test`.

- `src/api.ts`: typed fetch wrapper (`get`/`post`/`qs`), `ApiError` carrying status and hint, the `useApi` hook returning `loading | error | data`, and the `pct`/`num` formatters, which print missing values as `unavailable`, never 0. `src/hooks.ts`: `usePair` (herb/drug selection shared across pages).
- `components/Layout.tsx` sidebar, header, and the permanent research notice. `components/ui.tsx` cards, stat tiles, states, `SearchPick`.
- Pages: Overview, InteractionExplorer, CompoundExplorer, KnowledgeGraph (Cytoscape, filters, node details), EvidenceExplorer, ModelLab (Recharts: curves, calibration, selective prediction, error tables), FormulationLab, Reports.
- Every page renders explicit loading, empty, error and "data unavailable" states. No page contains literal result numbers.
- FormulationLab has two modes: a searchable list of saved IMPPAT formulations (sends `formulation_id`; coverage floor applies) and compose-your-own (sends herbs and shares).
- Tests (vitest, 10 in `src/app.test.tsx`): notice on every page, navigation across the eight modules, no clinical-probability wording, "not built" instead of zeros, distinct unavailable state, formulation lab input guard, saved-formulation selection, backend error shape, missing values formatted as unavailable, five separate concepts on the results page.
