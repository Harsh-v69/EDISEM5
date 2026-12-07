# Request/response flow: one interaction analysis

1. Interaction Explorer: user picks herb `piper-nigrum` and drug `warfarin`; hooks call `GET /api/interaction/analyze?herb=piper-nigrum&drug=warfarin`.
2. Vite proxy forwards to FastAPI. The access-log middleware times the request and adds `X-Research-Notice`.
3. `routers/interaction.py` → `services/interaction.analyze(store, herb, drug)`.
4. `get_store()` returns the in-memory `DataStore` (loaded once from parquet). If the core tables are missing → `unavailable()` → 503 JSON `{error:"data_unavailable", detail, hint}`.
5. `analyze` looks up the herb's compounds, their labels and out-of-fold probabilities, the herb–drug mechanistic aggregate (`labels.herb_drug_scores`), the stored `risk_rf`, the percentile, a bootstrap interval, drug substrate enzymes, and curated gold rows.
6. Response: separate blocks `mechanistic`, `research_risk`, `percentile`, `evidence`, `uncertainty`, plus `math`, `compounds`, `missing_information`, `limitations`, `notice`.
7. The page renders each block in its own card, with an explicit "unavailable" state, the formula text and the notice. Evidence Explorer calls `/api/interaction/{id}/evidence`; the Knowledge Graph page calls `/api/graph/subgraph`.
8. Exports (`/api/reports/*`) are generated from the same functions, so file and screen agree. They carry the notice and exclude restricted data.
