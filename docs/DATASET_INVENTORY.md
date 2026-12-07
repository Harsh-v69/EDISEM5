# Dataset inventory

Build in use: **IMPPAT 2.0 + SwissADME** (`data/processed/kg_meta.json` has no `source` key; the API reports `data_source: imppat`). It was supplied by the user on 2026-12-08 (DECISION_LOG D-011). An earlier open-data fallback build was removed; see `KNOWN_LIMITATIONS.md` for how to rebuild it.

## Raw sources (git-ignored `data/raw/`; URLs, hashes and licences in `data/manifest.json`, 58 files, all hash-verified)

| Source | Folder | Used for | Status |
|---|---|---|---|
| IMPPAT 2.0 (IMSc Chennai) | `data/raw/imppat` (3,392 compound pages, 1,575 formulation files, plants, therapeutics) | herbs, compounds, SwissADME CYP/P-gp predictions, targets, formulations, therapeutic uses | present (crawl blocked, B-001; supplied by user) |
| ChEMBL | `data/raw/chembl` | drug identity and metabolism | present |
| DGIdb | `data/raw/dgidb` | drug/compound-gene interactions | present |
| DDInter | `data/raw/ddinter` | drug-drug edges | present |
| TDC substrate sets (Carbon-Mangels and Hutter) | `data/raw/tdc_cyp` | drug to CYP2C9/2D6/3A4 substrate labels | present |
| Classical texts (archive.org) | `data/raw/texts` | GraphRAG corpus (not used by the app) | present |

## Built tables (git-ignored `data/processed/`)

| Table | Rows | Notes |
|---|---|---|
| nodes_Herb / Drug | 20 / 35 | `config/scope.yaml` |
| nodes_Compound | 1,696 | 1,651 with SwissADME predictions, 45 without |
| nodes_Target | 1,667 | gene symbols |
| edges_contains | 2,721 | 35-343 compounds per herb, median 93.5 |
| edges_predicted_cyp_inhibitor | 1,436 | all `SwissADME (via IMPPAT)`; CYP2C9 394, CYP1A2 365, CYP2D6 230, CYP2C19 227, CYP3A4 220 |
| edges_predicted_pgp_substrate | 482 | SwissADME |
| edges_modulates | 11,947 | IMPPAT target associations |
| edges_targets | 1,209 | DGIdb |
| edges_substrate_of / non_substrate_of | 53 / 31 | curated drug-CYP |
| edges_ddi | 377 | DDInter |
| labels/silver | 59,360 | 10,235 positive, 33,071 negative, 16,054 undetermined |
| phase4/results.csv, preds/ | 185 fold results, 185 prediction files | prior, mf (random pair only), rf, rf_leaky, mlp, gnn |
| phase5/herb_drug_risk, compound_drug_risk | 700 / 59,360 | out-of-fold RF risk |
| phase5/formulations | 1,573 | 777 contain a scoped herb, 529 contain two or more (optimisable) |
| rag/ | text corpus, index, answers | GraphRAG (Streamlit demo; not used by the new app) |

Committed to git: `data/manifest.json`, `data/manifest_opendata_fallback.json`, `data/gold/gold_hdi.csv` (12 curated pairs), `data/curated/substrate_supplement.csv`, and these inventory/dictionary copies (no restricted content: counts and field names only).
