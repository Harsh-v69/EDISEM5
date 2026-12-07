# Known limitations

## Science
1. **Predicted, not measured, inhibition.** Label 1 requires SwissADME-*predicted* CYP inhibition of an enzyme the drug is a substrate of. SwissADME is a structure-based model, so models trained on these labels partly reproduce its predictions. AUROC measures agreement with the rule; it is not validation against real interactions.
2. Silver labels are a mechanistic hypothesis, not a clinical truth. The 12-pair gold set (2 negatives, expert review pending) supports only qualitative case studies.
3. Only CYP1A2/2C9/2C19/2D6/3A4 inhibition and P-gp substrate flags are in the data; the mechanistic rule uses the CYP layer only. No induction, transporter inhibition, pharmacodynamics, dose, abundance, preparation or patient factors.
4. 27% of compound-drug pairs are undetermined; 45 of 1,696 compounds have no SwissADME record. 8 of 35 drugs have no substrate edge, so the rule cannot flag them (shown as missing information).
5. "No predicted inhibition" is label 0, a stronger statement than "unknown".
6. Known false alarm: ginger with warfarin (gold label 0). In the stored results it ranks first among all pairs in the cold-herb check and 90th percentile (rank 3 of 20 herbs) in the Interaction Explorer.
7. The drug side generalises poorly: in the cold-drug split models rank compounds well within a drug but not drugs for a compound (within-compound AUROC: RF 0.72, MLP 0.60, GNN 0.53). The graph model does not beat Random Forest on any cold split.
8. Bootstrap interval reflects compound sampling only. Percentiles are relative to 20 herbs.

## Data and engineering
9. IMPPAT data are licensed CC BY-NC-ND 4.0: keep them local, never publish or redistribute derived tables. The scripted crawl is blocked (B-001, resolved here by a user-supplied copy). Rebuilding from scratch is not possible without a new copy.
10. Formulation records list ingredients without quantities; shares are equal-part assumptions, and ingredients outside the 20 scoped herbs are not scored (the lab reports the unscored share).
11. Classical-text search/GraphRAG is not exposed in the new app (the Streamlit demo still has it). Jivha/Nadi is not implemented (needs a clinical partner and ethics approval).
12. The earlier open-data fallback build (Wikidata/LOTUS + Veith 2009) was deleted. To recreate it: restore the entries in `data/manifest_opendata_fallback.json` by running `opendata.fetch_wikidata()`, `opendata.fetch_veith()` and `python -m ayurveda_kg.opendata` into a **separate checkout**, because it writes into `data/processed/kg` and would overwrite the IMPPAT build. Its reports remain as `docs/kg_report_opendata.md` and `docs/labels_report_opendata.md`.
13. Local-only, single user, no authentication, by design.
