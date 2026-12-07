# Data quality report (IMPPAT build)

Computed from the tables on this computer, 2026-12-08.

| Check | Result |
|---|---|
| Integrity of raw files | 58 of 58 manifest entries match their SHA-256 |
| Null values in any KG table | none |
| Herbs with compounds | 20 of 20 (35-343 each) |
| Compounds | 1,696; 1,651 have SwissADME predictions, 45 have none (always undetermined) |
| Drugs without a substrate edge | aspirin, atenolol, digoxin, furosemide, hydrochlorothiazide, levothyroxine, metformin, sitagliptin (8 of 35): the mechanistic rule cannot flag them |
| Labels | 59,360 compound-drug pairs: 17.2% positive, 55.7% negative, 27.0% undetermined (never treated as negative) |
| CYP edges | 1,436, all SwissADME-predicted; none experimental |
| Formulations | 1,573 records; 777 contain a scoped herb; 529 have two or more (needed to re-weight) |
| Gold set | 12 pairs, 2 negatives, awaiting expert review |
| Stored model results | 185 fold results; equal to the stored `docs/phase4_results.md` |

## Problems that matter
1. All CYP inhibition is **predicted** (SwissADME), not measured. SwissADME is itself a structure-based model, so models trained on the labels partly reproduce its predictions. High AUROC is agreement with a rule built on predictions, not validation against real interactions.
2. 27% of pairs are undetermined and excluded from the mechanistic score; for some herb-drug pairs most compounds are undetermined (the Interaction Explorer lists the counts).
3. "No predicted inhibition" is treated as label 0.
4. Herb occurrence is binary: no abundance, plant part or preparation is modelled.
5. IMPPAT formulation records list ingredients, not quantities; shares assume equal parts per ingredient and ingredients outside the 20 scoped herbs carry no score.
6. Herb-level scores are relative to 20 herbs only.
