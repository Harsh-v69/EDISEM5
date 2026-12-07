# Contributions (claimable, with their limits)

1. **An explainable, local research application** over the existing knowledge-graph engine: eight pages, a FastAPI adapter (36 tests), a React front end (10 tests); five score concepts never merged; "unavailable" instead of zero; provenance on every screen; saved-formulation analysis and bounded re-weighting with a coverage floor.
2. **Leakage-controlled evaluation** with masked label edges, four split types, a leaky ablation (inflation up to +0.114 AUROC on cold-herb), grouped within-drug/within-compound AUROC, calibration and selective-prediction analysis, all recomputed from stored predictions.
3. **A measured limitation of generalisation** (see EXPERIMENTAL_RESULTS): in the cold-drug split models rank compounds well within a drug (within-drug AUROC 0.98-0.99) but are weak at ranking drugs for a compound (within-compound AUROC 0.72 RF, 0.60 MLP, 0.53 GNN). On cold-herb, RF recall at threshold 0.5 is 0.49 at precision 0.78.
4. **A negative result about graph learning**: the GNN does not beat Random Forest on any cold split (0 of 3).
5. **An open-data fallback pipeline** (Wikidata/LOTUS + Veith 2009) that was built and tested when the primary source was inaccessible; its data were later removed, its code and tests remain.

Not contributions: clinical validity, interaction prediction beyond the rule, CellGemma integration (not done), a systematic literature review.
