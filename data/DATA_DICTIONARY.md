# Data dictionary

## Nodes
- **Herb** `id` (`herb:<name>`), `name`, `aliases`, `common`.
- **Compound** `id` (`cpd:<InChIKey>`), `name`, `inchikey`, `smiles`, `pubchem_cid`, `chembl_id`, `phy_ids` (IMPPAT ids merged), `n_merged`, `synonyms`, `has_adme` (true when SwissADME predictions exist for the compound). The open-data fallback build adds a `wikidata` column.
- **Drug** `id` (`drug:<name>`), `name`, `cls` (therapeutic class), `chembl_id`, `aliases`.
- **Target** `id` (`gene:<symbol>`), `symbol`, `is_cyp`.

## Edges
| Type | Columns | Meaning |
|---|---|---|
| contains | src herb, dst compound, parts, n_refs | herb contains compound (occurrence, not abundance) |
| predicted_cyp_inhibitor | src compound, dst CYP gene, source | `source` names the origin: `SwissADME (via IMPPAT)` here (the fallback build used Veith 2009 experimental or in-house RF) |
| predicted_pgp_substrate | src compound, dst gene, source | SwissADME P-gp substrate prediction |
| modulates | src compound, dst gene, sources | IMPPAT compound-target association |
| substrate_of / non_substrate_of | src drug, dst CYP gene, source | curated substrate or verified non-substrate |
| targets | src, dst gene, sources, interaction_types, score | DGIdb |
| ddi | src, dst drug, level, source | DDInter severity |

## Tables
- **silver** (`compound`, `drug`, `label`, `enzymes`): label 1 = predicted inhibition of an enzyme the drug is a substrate of (enzymes lists them, `;`-separated); 0 = drug has a verified non-substrate or compound has no predicted inhibition of its enzymes; −1 = undetermined. **−1 is never a negative.**
- **compound_drug_risk** (`compound`, `drug`, `p`): out-of-fold Random Forest probability that label = 1.
- **herb_drug_risk** (`herb`, `drug`, `risk_rf`, `n_compounds`, `risk_silver`): `risk_rf` = mean `p` over the herb's compounds; `risk_silver` = share of labelled compounds with label 1.
- **gold_hdi.csv**: `herb, drug, pmid, label, mechanism, evidence, confidence, citation, finding, verification`.

## API score blocks (never combined)
`mechanistic` (n_positive / (n_positive + n_negative), unavailable if none labelled), `research_risk`, `percentile`, `evidence` (status + records), `uncertainty` (bootstrap interval over compounds).
