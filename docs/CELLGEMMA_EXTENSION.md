# CellGemma: feasibility note (optional, not a dependency)

**Status: not integrated. No CellGemma output exists in this project, and none is simulated.**

## What it is (from public announcements; developer-reported, not independently verified here)
CellGemma is described as a Google DeepMind open-weights model, a fine-tune of Gemma 4 E4B, that predicts how a cell's gene expression changes under a perturbation. Reported properties: gene-token inputs, a dataset-specific expression decoder, Apache 2.0 licence, roughly 18 GB of GPU memory. Benchmarks are the developers' own. Check the model card and licence before any use.

## Fit with this project
Our task is herb–drug interaction via CYP-mediated pharmacokinetics. CellGemma predicts transcriptional response of a cell to a perturbation; it does not predict inhibition of a drug-metabolising enzyme, plasma exposure, or a herb–drug interaction. It is therefore **not** a replacement for any current component.

## Where it could add value (hypotheses, untested)
1. **Pharmacodynamic/induction signal**: expression response of hepatocyte-like cells to a herb's major compounds could hint at CYP/transporter *induction* (e.g. CYP3A4, ABCB1), a mechanism the current rule does not model. Needs a model that accepts small-molecule perturbations, which must be checked on the model card.
2. **Target-level evidence layer**: an additional, separately labelled evidence class "computational_expression_response".

## Integration design if pursued
- Optional adapter `ayurveda_kg/ext/cellgemma.py`, imported lazily; the app works when absent; Model Lab shows "not installed".
- Inputs/outputs cached as files with model version and hash; results appear only as a separate evidence class, never merged into the mechanistic score or research risk.
- Validation first: does induction signal rank known inducers (rifampicin, St John's wort) above non-inducers? Report failure honestly.

## Blockers
GPU memory: this machine has an RTX 3050 Laptop GPU with 6 GB, well under the roughly 18 GB reported, so it could not run locally without quantisation or a different machine, perturbation type support for small molecules, licence review, and absence of any expert validation. Decision: **defer** (also not feasible on this hardware as reported).
