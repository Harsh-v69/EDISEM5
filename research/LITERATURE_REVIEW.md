# Literature review (limited, verification status stated per entry)

**Method and honesty note.** Entries were identified by web search on 2026-12-07 and checked only at the level of title, venue and abstract/snippet unless stated. Nothing here has been read in full by the project team. Anything under "Leads" is unverified and must not be cited until read. This is a scoping note, not a systematic review.

## A. Sources this project actually uses (identity and venue confirmed by search)
1. Veith H, Southall N, Huang R, et al. Comprehensive characterization of cytochrome P450 isozyme selectivity across chemical libraries. *Nature Biotechnology* 27(11):1050–1055, 2009. doi:10.1038/nbt.1581. 17,143 compounds against CYP1A2, 2C9, 2C19, 2D6, 3A4; data in PubChem AID 1851. *Used for:* CYP inhibition data in the earlier open-data fallback build only; the current build uses SwissADME predictions.
2. Vivek-Ananth RP, Mohanraj K, Sahoo AK, Samal A. IMPPAT 2.0: an enhanced and expanded phytochemical atlas of Indian medicinal plants. *ACS Omega* 8(9):8827–8845, 2023. doi:10.1021/acsomega.3c00156. *Used for:* the original (currently inaccessible) herb/compound source; licence restricts redistribution. (Author list as given in the preprint listing; verify against the ACS page.)
3. Rutz A, et al. The LOTUS initiative for open knowledge management in natural products research. *eLife* 11:e70780, 2022. Over 750,000 structure–organism pairs, hosted on Wikidata. *Used for:* herb→compound occurrences in the fallback build.
4. Huang K, et al. Therapeutics Data Commons: machine learning datasets and tasks for drug discovery and development. NeurIPS 2021 Datasets and Benchmarks. arXiv:2102.09548. *Used for:* distribution of the CYP datasets.
5. Xiong G, et al. DDInter: an online drug–drug interaction database towards improving clinical decision-making and patient safety. *Nucleic Acids Research* 50(D1), 2022. *Used for:* drug–drug edges (the project's manifest names DDInter 2.0; the 2.0 paper is NAR 2024, 53(D1); confirm which release was downloaded before citing).
6. Hamilton WL, Ying R, Leskovec J. Inductive representation learning on large graphs. NeurIPS 2017. arXiv:1706.02216. *Used for:* the GraphSAGE-style GNN baseline.

## B. Related work found (abstract-level only)
7. "Artificial Intelligence Models and Tools for the Assessment of Drug–Herb Interactions." *Pharmaceuticals* 2025, 18(3):282. Review of ML, deep learning, knowledge-graph and network-pharmacology approaches. Search found no review combining a knowledge graph with CYP-focused herb–drug prediction. [VERIFY authors and details]
8. DDI-Bench, arXiv:2410.18583. Argues that i.i.d. splits for DDI do not reflect drug development and proposes cluster-based distribution-shift splits. [VERIFY authors and final venue]

## C. Leads, not verified, do not cite
- The SwissADME paper (Daina, Michielin, Zoete, 2017, Scientific Reports) is the natural citation for the CYP/P-gp predictions now in use; not yet searched or verified. [VERIFY]
- A 2026 PLOS Computational Biology perspective on auditable cold-start evaluation for drug-interaction prediction (found as a search result titled "Beyond unseen entities…").
- ColdDDI (arXiv 2610.05590): cold-start DDI benchmark with knowledge-graph evidence.
- Reviews on graph models for CYP-isoform prediction and on in-silico modelling of CYP-mediated herb–drug interactions (2022, 2025).

## D. What the literature positions suggest (cautious)
Cold-start / entity-disjoint evaluation is increasingly argued for in DDI prediction (items 8 and leads); our cold-compound, cold-herb and cold-drug splits plus a label-edge leakage ablation follow that practice. We have not established novelty beyond this scoped application.
