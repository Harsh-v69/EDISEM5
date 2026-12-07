# Final delivery report: Ayurveda Research Lab (updated 2026-12-08)

## 1. What was delivered
A local web app (React/Vite/TypeScript/Tailwind + FastAPI) built as an adapter over the existing `ayurveda_kg` engine, with eight pages: Overview, Interaction Explorer, Compound Explorer, Knowledge Graph, Evidence Explorer, Model Lab, Formulation Lab, Research Reports. The research-only notice appears on every page and export. The five concepts (mechanistic score, research risk, percentile, evidence, uncertainty) are never combined; undetermined labels are never negatives; a mechanistic score with no labelled compounds is "unavailable", not zero.

## 2. Data
The app runs on the **IMPPAT 2.0 + SwissADME build you supplied** (B-001 resolved). Integrity: all 58 files in the committed manifest match their SHA-256; the stored phase-4 results are identical to `docs/phase4_results.md`.

| | |
|---|---|
| Herbs / drugs / compounds / targets | 20 / 35 / 1,696 / 1,667 |
| Labelled pairs | 59,360: 10,235 positive, 33,071 negative, 16,054 undetermined |
| Herb-drug risks | 700 |
| Formulations | 1,573 (777 with a scoped herb, 529 optimisable) |
| Model evaluation | 185 fold results |

Earlier, while IMPPAT was unavailable, I built an open-data fallback (Wikidata/LOTUS + Veith 2009). You deleted its data; its code (`ayurveda_kg/opendata.py`) and tests remain. Nothing from it is in the current results.

**Licence:** IMPPAT is CC BY-NC-ND 4.0. Everything stays on this computer. Pair exports list compounds by name and carry a do-not-redistribute note.

## 3. Verification (2026-12-08)
| Check | Result |
|---|---|
| Engine tests | 275 passed, 6 skipped (HTML fixtures withheld for licence reasons) |
| Backend tests (run from `backend/`) | 36 passed |
| Frontend tests | 10 passed; production build succeeds |
| API | formulation analyse and re-weight verified on a real record (coverage floor applied, 120 therapeutic uses); all five exports return 200 |
| UI | all eight pages checked in a browser against the live API |
| Bug found and fixed | Formulation Lab: choosing a single filtered formulation did not register |

## 4. Key measured results (full tables: `research/EXPERIMENTAL_RESULTS.md`)
- RF AUROC: cold-compound 0.945, cold-herb 0.885, cold-drug 0.985, random-pair 0.995. Leakage inflation: +0.053, +0.114, +0.012, +0.005.
- The GNN does not beat RF on any cold split (0 of 3) and gains over the zero-layer MLP only on cold-drug and random-pair.
- Cold-drug: within-drug AUROC 0.98-0.99, within-compound AUROC RF 0.72, MLP 0.60, GNN 0.53: models rank compounds for a drug, not drugs for a compound.
- Cold-herb RF at 0.5: precision 0.78, recall 0.49; Brier 0.114; ECE 0.071.
- Gold set (12 pairs, unreviewed): the ginger-warfarin false alarm persists (gold 0; cold-herb RF score ranks first of all pairs). The glycyrrhiza pairs (pharmacodynamic) score 0.000 on the CYP rule, as expected. Curcuma-tacrolimus (gold 1) gets a low rule score (0.112).
- **Caveat:** labels are SwissADME-*predicted* inhibition, so agreement with the rule is not validation against real interactions.

## 5. Decisions and blockers
`docs/DECISION_LOG.md` D-001...D-014; `docs/BLOCKERS.md`. No engine definition or stored result was changed.

## 6. Not done
Classical-text search/GraphRAG page; Jivha/Nadi (needs a clinical partner); CellGemma (assessed only, `docs/CELLGEMMA_EXTENSION.md`; it would not fit the 6 GB GPU as reported); expert review of the gold set; extra experiments (multi-seed calibration, ensembles). The literature review is limited and partly unverified; the paper is a skeleton.

## 7. Safety and compliance
Servers bind 127.0.0.1 only. Nothing was pushed, no commit made, remote unchanged. No deployment. Restricted data is git-ignored and never exported beyond the pair report above.

## 8. Start the app (Windows, two terminals, project root `D:\Nirmit\School.IMP\TY\EDI\EDISEM5`)
```powershell
cd backend; ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
```powershell
cd frontend; npm run dev
```
Open http://127.0.0.1:5173 (API docs: http://127.0.0.1:8000/docs). Full setup: `docs/SETUP_WINDOWS.md`.

## 9. Where things are
Docs: `docs/`. Research: `research/`. Code: `backend/`, `frontend/`, `ayurveda_kg/opendata.py`.
