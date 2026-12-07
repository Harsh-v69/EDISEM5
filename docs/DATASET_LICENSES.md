# Dataset licences and restrictions

Licence strings are those recorded in `data/manifest.json` at fetch time. **Verify exact terms before any release.** This application is local only.

| Source | Used for | Licence as recorded | Restriction that matters here |
|---|---|---|---|
| IMPPAT 2.0 (IMSc Chennai) | original herb/compound/SwissADME layer | CC BY-NC-ND 4.0 | No derivatives, no redistribution of derived tables, no public hosting. **In use** (user-supplied built copy; the site blocks scripted crawling). Keep local |
| Wikidata (LOTUS-fed occurrences) | herb-compound occurrences in the earlier fallback build only (data deleted) | CC0 1.0 | none; cite Wikidata |
| Veith et al. 2009 via TDC (PubChem AID 1851) | CYP inhibition data in the earlier fallback build only (data deleted) | "TDC / Veith et al. 2009; cite both" | cite both |
| ChEMBL | drug identity, metabolism table | CC BY-SA 3.0 | share-alike for derived data; cite |
| DGIdb | drug-gene interactions | "open data (verify terms)" | verify before release |
| DDInter 2.0 | drug-drug interactions | "public; cite" | verify before release |
| TDC / Carbon-Mangels and Hutter 2011 | CYP2C9/2D6/3A4 substrate labels | "cite both" | cite both |
| Classical texts (Kaviratna Charaka, Bhishagratna Sushruta) | GraphRAG corpus (not used by the app today) | public domain (US) | scan provenance on archive.org |
| DrugBank | not used | academic licence needed | |
| Literature gold set | evaluation | hand-curated citations (PMIDs) | pending expert review |

What the app exports: derived scores, metrics, evidence records and, for a pair report, the herb's compounds by name with their label, enzymes and scores. Those lists are IMPPAT-derived: every export carries a do-not-redistribute note, and you should not publish them. The app never exports SMILES, InChIKeys, target edges or raw pages (tested).
