# Windows setup (local only)

Tested with the project venv on Python 3.12.10, plus Node 24 and npm 11, on Windows 11.

```powershell
cd D:\Nirmit\School.IMP\TY\EDI\EDISEM5
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r backend\requirements.txt
cd frontend; npm install; cd ..
```

**Data.** The repository holds none. Without `data/processed`, the app starts and every data page shows "data unavailable". Ways to get data:

0. **Copy a built IMPPAT build** (what this checkout uses): put the `raw` and `processed` folders at `data\raw` and `data\processed`, so that `data\processed\kg\nodes_Compound.parquet` exists, then restart the backend. Check integrity against `data/manifest.json` (SHA-256 per file). Keep it local.

1. Open-data fallback build (used earlier in this project; **write it into a separate checkout**, it overwrites `data/processed/kg`), from the repo root, in order:
```powershell
.venv\Scripts\python -m ayurveda_kg.ingest.fetch_all
.venv\Scripts\python -c "from ayurveda_kg import opendata; opendata.fetch_wikidata(); opendata.fetch_veith()"
.venv\Scripts\python -m ayurveda_kg.opendata
.venv\Scripts\python -c "from ayurveda_kg import phase3; phase3.run(report_path='docs/labels_report_opendata.md')"
.venv\Scripts\python -c "from ayurveda_kg import phase5; phase5.build_risk()"
.venv\Scripts\python -m ayurveda_kg.phase4
```
(`fetch_all` may stop on a slow archive.org download, see BLOCKERS B-002; the later steps do not need those texts. ChEMBL alone: `python -c "from ayurveda_kg.ingest.fetch_all import fetch_chembl; fetch_chembl()"`. `phase4` takes hours; the Model Lab shows whatever has been stored so far.)

2. IMPPAT build: only if you obtain the IMPPAT pages lawfully (BLOCKERS B-001), then follow the main README.

**Start.** Two terminals:
```powershell
cd backend; ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
```powershell
cd frontend; npm run dev
```
Open http://127.0.0.1:5173 (API docs at http://127.0.0.1:8000/docs). Both bind to this computer only. Do not change the host to 0.0.0.0 (IMPPAT licence).

**Tests.**
```powershell
.venv\Scripts\python -m pytest -q
cd backend; ..\.venv\Scripts\python -m pytest tests -q; cd ..
cd frontend; npm test; npm run build
```
Troubleshooting: if pandas imports fail after a mixed install, reinstall with `pip install --force-reinstall --no-deps pandas numpy pyarrow scipy scikit-learn`.
