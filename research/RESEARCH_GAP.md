# Research gap (provisional)

Based on the limited scan in `LITERATURE_REVIEW.md`, not on a systematic search.

1. **Herb–drug work leans on interaction lists and network pharmacology.** The one 2025 review located reports AI methods for drug–herb interactions broadly; we did not find, in this scan, an open, leakage-controlled benchmark linking Ayurvedic herbs to CYP-mediated pharmacokinetic hypotheses. (Absence in a short search is not proof of absence.)
2. **Evaluation honesty.** Cold-start and leakage concerns are argued in DDI literature; herb–drug pipelines rarely report label-edge masking, cold-herb splits, or how much a mechanistic rule label can be re-learned from structure.
3. **Reporting uncertainty and unknowns.** Treating undetermined compounds as unknown, not negative, and keeping mechanistic score, model risk, percentile, evidence and uncertainty separate, is a design stance rather than a proven advance.

## Gap this project can honestly address
A transparent, reproducible, explainable local pipeline and an audit of how far a rule-defined herb–drug hypothesis score is learnable, leakage-controlled, and calibrated, with explicit failure cases. It **cannot** claim clinical validity: the only external check is a 12-pair, unreviewed gold set.
