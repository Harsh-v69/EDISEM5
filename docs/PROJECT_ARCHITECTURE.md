# Architecture

```
 browser (127.0.0.1:5173)
   React + Vite (8 pages, Cytoscape, Recharts)
        │  /api/*  (Vite dev proxy)
        ▼
 FastAPI (127.0.0.1:8000)  routers → services (adapter layer)
        │ imports
        ▼
 ayurveda_kg  (existing engine, unchanged)  ──reads──▶  data/processed/{kg,labels,phase4,phase5}/ (parquet/csv, local only)
```

- `ayurveda_kg/` engine plus `opendata.py` (new fallback ingestion).
- `backend/app/` config, errors, routers (health, catalog, interaction, graph, models, formulations, reports), services (store, provenance, interaction, graph, models, formulations, reports).
- `frontend/src/` api client, hooks, shared UI, Layout (with the permanent research notice), eight pages.
- `data/` local artefacts. Raw and processed folders are git-ignored.
- `docs/`, `research/` documentation and paper material.

Boundaries: services never invent values; absent artefacts produce HTTP 503 `data_unavailable`; the frontend shows the message and never a placeholder. No database, no external network calls at request time.
