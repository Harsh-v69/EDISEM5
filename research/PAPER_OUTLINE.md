# Paper outline

Working title: *A leakage-controlled, explainable knowledge-graph pipeline for mechanistic herb–drug interaction hypotheses: what a rule label teaches, and what it does not.*

1. Introduction: herb–drug interaction risk, CYP-mediated PK, why interpretability and honesty about unknowns matter.
2. Related work (from LITERATURE_REVIEW, verified entries only).
3. Data: IMPPAT/SwissADME sources, licences, label definition, unknown ≠ negative (optionally the open-data fallback as a robustness check).
4. Methods: KG schema, silver labels, masking, models, splits, risk and percentile definitions, uncertainty.
5. Results: split table, leakage ablation, grouped AUROC, calibration/selective prediction, gold-set qualitative table with the ginger–warfarin false alarm.
6. Discussion: circularity, why high AUROC is not validation, drug-side weakness, what would be needed (IMPPAT/SwissADME labels, independent inhibition assays, clinical review).
7. Limitations and ethics: research-hypothesis notice, licences, no clinical use.
8. Conclusion.
