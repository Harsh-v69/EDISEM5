# Experiment guide

Entry point: `python -m ayurveda_kg.phase4 [--models prior,rf,rf_leaky,gnn,mlp] [--splits cold_compound,cold_herb,cold_drug,random_pair]`.

- Output: `data/processed/phase4/results.csv` (one row per split/model/seed/fold: n_train, auroc, auprc, p_at_100, n_test, n_pos, seconds) and `preds/<split>_<model>_s<seed>_f<fold>.parquet` (compound, drug, label, p, fold).
- Resumable: finished folds are skipped on restart; a crash loses at most one fold.
- Models: `prior` (frequency baseline), `rf` (Random Forest on features with label edges masked), `rf_leaky` (ablation: label edges kept), `mf` (matrix factorisation, random-pair split only), `gnn` (hetero-GraphSAGE), `mlp` (same, zero message-passing layers). GNN/MLP run seeds 0–2; RF/prior seed 0.
- Interpreting: compare `rf` vs `rf_leaky` for leakage inflation; compare `gnn` vs `mlp` for whether graph structure helps. Labels come from SwissADME predictions, so agreement is with a rule, not with reality; see KNOWN_LIMITATIONS.
- Derived analyses are computed on request by the API (`/models/*`) from the stored predictions; nothing is cached on disk.
- Reports: `phase4_report.build(report_path=...)` renders a markdown summary; pass a different path so the stored `docs/phase4_results.md` (IMPPAT-era numbers) is not overwritten.
- Add a model: implement a `fit_predict` in `baselines.py`/`gnn.py`, register it in `phase4.run`, add a test.
