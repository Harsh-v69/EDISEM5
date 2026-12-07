# DRAFT (skeleton). Only completed experiments appear; every number is from `EXPERIMENTAL_RESULTS.md`.

**Status:** not for submission. Related work is limited and partly unverified; labels are SwissADME predictions; the gold set is unreviewed.

## Abstract (draft)
We describe a local, explainable knowledge-graph pipeline for mechanistic herb-drug interaction hypotheses covering 20 Ayurvedic herbs, 1,696 IMPPAT compounds and 35 drugs. A rule defines a compound-drug label (SwissADME-predicted CYP inhibition of an enzyme the drug is a substrate of); 59,360 pairs are classified (17.2% positive, 55.7% negative, 27.0% undetermined and never treated as negative). Under cold-compound, cold-herb, cold-drug and random-pair evaluation with label-edge masking, a Random Forest reaches AUROC 0.945, 0.885, 0.985 and 0.995; a graph neural network does not exceed it on any cold split (0.903, 0.837, 0.969). Giving the forest the label-source edges inflates AUROC by up to +0.114 (cold-herb). Because the labels derive from predictions, these figures measure agreement with a rule, not interaction prediction. Models rank compounds within a drug well but are weak at ranking drugs for a compound (cold-drug within-compound AUROC 0.72 for RF). On a 12-pair gold set the known ginger-warfarin false alarm persists (gold label 0; cold-herb RF score ranks it first of all 700 pairs).

## 1 Introduction / 2 Related work
To be written from verified entries 1-8 in LITERATURE_REVIEW.md only.

## 3 Data and labels
Sources and licences: DATASET_LICENSES.md. Counts: DATASET_INVENTORY.md. Quality: DATA_QUALITY_REPORT.md.

## 4 Methods
RESEARCH_METHODOLOGY.md.

## 5 Results
| Split | prior | RF | RF leaky | MLP | GNN |
|---|---|---|---|---|---|
| cold compound | 0.714 | 0.945 | 0.998 | 0.906 | 0.903 |
| cold herb | 0.704 | 0.885 | 0.999 | 0.842 | 0.837 |
| cold drug | 0.500 | 0.985 | 0.997 | 0.955 | 0.969 |
| random pair | 0.710 | 0.995 | 1.000 | 0.975 | 0.981 |

(AUROC, mean over folds, GNN/MLP also over 3 seeds; matrix factorisation on random-pair only: 0.996. Full table with AUPRC, spreads and grouped AUROC: EXPERIMENTAL_RESULTS.md.) Leakage inflation (RF leaky minus RF): +0.053, +0.114, +0.012, +0.005. The GNN exceeds the zero-layer MLP on cold-drug (+0.014) and random-pair (+0.006) and not on cold-compound or cold-herb, so the evidence that message passing helps is limited.

## 6 Discussion
Labels are predictions; independent CYP assay labels for natural products, expert review of the gold set and clinical pharmacology input would be needed for validation. Pharmacodynamic pairs (glycyrrhiza with diuretics) score near zero on the CYP rule, as expected.

## 7 Limitations / ethics
KNOWN_LIMITATIONS.md. Research hypothesis only; no clinical use; IMPPAT-derived data not redistributed.
