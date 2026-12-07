# Technical decisions

The dated decision table is `DECISION_LOG.md`. Rationale for the structural choices:

- **Adapter, not rewrite.** `backend/` imports `ayurveda_kg` and only assembles its outputs. This is why the API tests compare against `demo.service.explain_pair` and the label aggregation directly.
- **Working directory = repository root.** The engine uses relative data paths; setting it once in `backend/app/config.py` is smaller and safer than editing every engine module.
- **Honest unavailability.** The store reports which artefacts exist; endpoints return HTTP 503 `data_unavailable` with how to provide the data. The frontend renders that as a distinct state. No endpoint has a demo or placeholder mode.
- **IDs.** Herb and drug API ids are slugs of the scope names (`piper-nigrum`, `warfarin`); interaction id is `<herb>--<drug>`; graph node ids are the engine ids (`herb:`, `cpd:`, `gene:`, `drug:`) plus `study:<PMID>`.
- **Five concepts stay separate** in the API payload (`mechanistic`, `research_risk`, `percentile`, `evidence`, `uncertainty`); a test asserts no combined number exists.
- **Uncertainty.** Bootstrap interval of the herb mean over its compounds (D-010). Calibration, Brier and ECE for the model are in the Model Lab, computed from stored out-of-fold predictions.
- **Model Lab caching** is keyed by the modification time of `results.csv` and the number of prediction files, so it never serves stale numbers while evaluation is running.
- **Frontend:** Vite 8, React 19, TypeScript 7, Tailwind 4, React Router 7 (react-router-dom), Recharts 3, Cytoscape 3, Vitest 5. The dev server proxies `/api` to `127.0.0.1:8000`, so the browser never needs CORS.
- **Local only:** servers bind 127.0.0.1; CORS allows only localhost origins; no deployment files exist.
- **PDF:** reportlab (pure Python, no system dependency).
- **Not used:** MLflow (not needed to run experiments; run records are the CSV/parquet files written by `phase4`), Neo4j, a database.
