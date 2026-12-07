# Project audit (2026-12-07)

Scope: the public `main` branch of EDISEM5 (commit `72dc2d5`), cloned to this computer. No local or unpublished changes existed.

## 1. What exists

| Layer | Modules (`ayurveda_kg/`) | Notes |
|---|---|---|
| Ingestion | `ingest/{fetch,fetch_all,chembl,imppat,crawl_imppat,crawl_formulations}.py`, `manifest.py` | polite 1 req/s cached downloader; every file recorded in `data/manifest.json` with URL, licence, SHA-256 |
| Knowledge graph | `resolve.py`, `build.py`, `kg.py`, `validate.py`, `report.py` | Herb, Compound (InChIKey), Target (gene symbol), Drug; 8 edge types; parquet + NetworkX |
| Labels | `labels.py`, `masking.py`, `splits.py`, `curated.py`, `phase3.py` | silver label 1/0/-1 per compound-drug; label-source edges masked; cold-compound/herb/drug splits; 12-pair gold set |
| Models | `features.py`, `baselines.py` (prior, RF, MF), `gnn.py` (hetero-GraphSAGE and a 0-layer MLP ablation), `evaluate.py`, `phase4.py`, `phase4_report.py` | resumable per fold; seeds recorded |
| Risk and composition | `risk.py`, `compose.py` (LP optimiser), `phase5.py` | out-of-fold RF risk; formulation re-weighting |
| GraphRAG | `rag/*`, `phase6.py` | passages, alias lexicon, text graph, KG facts, cited generation (Gemini or local qwen3:8b) |
| Demo | `demo/*` (Streamlit) | superseded here by the React app, left intact |
| Jivha/Nadi | `vision_nadi/agreement.py` | only Cohen's kappa; no model (needs a clinical partner and ethics approval) |

## 2. Data on this computer

- **The repository contains no data.** `data/raw/` and `data/processed/` are git-ignored (IMPPAT licence). Only `data/manifest.json`, `data/gold/gold_hdi.csv`, `data/curated/substrate_supplement.csv` and the two config files are committed.
- **No built copy exists elsewhere on this computer** (searched `D:\` and the user profile for the KG parquet files and IMPPAT pages).
- **Update 2026-12-08:** the user supplied the built `data/raw` and `data/processed`; see `DATASET_INVENTORY.md`. The audit below describes the state at the start.
- **IMPPAT cannot be crawled now.** It answers scripts with a Cloudflare challenge (HTTP 403). Not circumvented. See `BLOCKERS.md` B-001.
- No trained model artefacts are stored (the code retrains; RF fits take about 20 s per fold, the GNN about 3 s per fold on the RTX GPU).

## 3. Tests

Before any change: `pytest -q` gave **248 passed, 27 skipped** (the skips need data that is not in the repo). After this work see `FINAL_DELIVERY_REPORT.md`.

## 4. Callable engine functions reused by the API (no duplicated business logic)

`kg.load_tables`, `labels.herb_drug_scores`, `phase5.build_problem`, `compose.optimise`, `phase4.summarize`, `phase4.gold_model_scores`, `phase4_report.load_preds/grouped_table`, `labels.gold_vs_silver`, `curated.load_gold`, `scope.load_scope`; the tests also call `demo.service.explain_pair` as the reference implementation.

## 5. Known limitations and bugs found

1. The stored October results (RF beats GNN on every cold split; leakage inflation up to +0.114 AUROC; ginger-warfarin false alarm) refer to IMPPAT data that cannot be rebuilt here; they are documented in `docs/phase4_results.md` and are preserved, not overwritten.
2. `build.load_tdc` globs `data/raw/tdc_cyp/*.tab` and takes the gene from the filename prefix, so adding any other CYP `.tab` file to that folder silently corrupts the substrate labels (guarded by a test; see DECISION_LOG D-009).
3. `ingest/crawl_imppat.py` runs at import time (no `main` guard); harmless with `python -m`, awkward to test.
4. `fetch_all` aborts the whole run on one slow text download before reaching ChEMBL (BLOCKERS B-002). ChEMBL was fetched separately.
5. `requirements.txt` pins `pillow<13` indirectly through streamlit; PDF generation therefore uses `reportlab<5.1`.
6. Demo used relative paths from the repository root (the API reuses that by setting the working directory, D-004).
7. Gold set: 12 pairs, 2 negatives, pending expert review.
