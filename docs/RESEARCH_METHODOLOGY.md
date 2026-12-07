# Research methodology

**Question.** Can a transparent, leakage-controlled knowledge-graph pipeline rank Ayurvedic herb–drug pairs by *mechanistic* interaction plausibility, and how far can that ranking be trusted?

## Definitions (unchanged from the engine; see `ayurveda_kg/labels.py`, `risk.py`, `compose.py`)
- **Label** `label(c, D)`: 1 if compound c is predicted to inhibit a CYP enzyme of which drug D is a known substrate; 0 if D has a verified non-substrate relation or c has no predicted inhibition of D's enzymes; −1 if undetermined. Unknown is never negative.
- **Mechanistic score** `M(H, D) = #label1 / #label{0,1}` over H's compounds. If no compound is labelled, M is *unavailable*, never 0.
- **Research risk** `R(H, D)` = mean over H's compounds of the out-of-fold Random Forest probability that label = 1 (5-fold, grouped by compound so a compound is never scored by a model that trained on it).
- **Percentile** = share of the 20 scoped herbs with `R ≤ R(H, D)` for that drug.
- **Evidence** = curated literature records (gold set), displayed beside, never merged into, the scores.
- **Uncertainty** = 95% bootstrap interval of R over the herb's compounds. It does not express calibration or clinical confidence.
- **Formulation risk** `R(F, D) = Σ w_h R(h, D)`, minimised by a linear programme subject to weight bounds (HiGHS).

## Leakage control
The edges that define the label (predicted inhibitor, substrate, non-substrate) are masked from model features (`masking.py`; a test fails if any remains). Splits: cold-compound, cold-herb, cold-drug (group-held-out folds) and random-pair; `rf_leaky` is an ablation that keeps the label edges, to measure inflation.

## Evaluation protocol
`phase4.py` runs prior, RF, rf_leaky, a heterogeneous GraphSAGE GNN and a zero-layer MLP over 5 folds (× 3 seeds for GNN/MLP). Metrics: AUROC, AUPRC, P@100. The app derives calibration, Brier, ECE, a confusion matrix and a selective-prediction curve from the stored out-of-fold predictions; grouped within-drug and within-compound AUROC test whether the model ranks *within* a drug rather than just learning which drugs are common positives.

## What this build can and cannot support
Labels come from SwissADME-predicted CYP inhibition (a structure-based model) joined to curated substrate data. High AUROC therefore measures how well models reproduce a rule built on predictions; it must not be reported as validation against real interactions. Real validation uses the 12-pair gold set and is qualitative only. (The earlier open-data fallback build was more circular still: its labels came from a fingerprint model the risk model also read.) See `KNOWN_LIMITATIONS.md`.
