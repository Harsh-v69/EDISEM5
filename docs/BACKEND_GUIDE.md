# Backend guide

Run (from `backend/`): `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Interactive docs: http://127.0.0.1:8000/docs.

- `app/config.py` sets repo root as working directory (D-004), the notice text, paths, localhost-only CORS.
- `app/errors.py`: `ApiError` with `not_found` (404) and `unavailable` (503).
- `services/store.py`: `DataStore.load()` reads artefacts through engine loaders; `status()` reports which exist; indexes are built once.
- `services/models.py`: Model Lab computations with caches keyed by `results.csv` mtime and prediction-file count, guarded by a lock. Metrics are recomputed from stored predictions, never hardcoded.
- `services/formulations.py`: wraps `compose.optimise`; reports that the therapeutic-coverage floor is **not applied** when use data is missing.
- `services/reports.py`: CSV and PDF generation.

Tests: from `backend/`: `..\.venv\Scripts\python -m pytest tests -q` (36 tests: parity with the engine, unknown-stays-unknown, no restricted export, 503 behaviour, caching).
Add an endpoint by adding a router function, a service function, a test, and a row to `API_REFERENCE.md`.
