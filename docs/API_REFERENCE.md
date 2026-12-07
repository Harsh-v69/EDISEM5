# API reference (all under `/api`, GET unless stated)

| Route | Purpose |
|---|---|
| `/health` | liveness, artefact availability |
| `/overview` | counts, provenance, limitations, notice |
| `/herbs`, `/drugs` | scope lists with slug ids |
| `/herbs/{herb_id}/compounds` | compounds of a herb; optional `drug` adds label and p(c, D) per compound |
| `/compounds/{compound_id}` and `/structure.svg` | compound card, RDKit structure |
| `/evidence` | curated literature records, filterable |
| `/interaction/analyze?herb=&drug=` | five separate blocks for a pair |
| `/interaction/{herb}--{drug}/evidence` | evidence status, studies, mechanistic chain |
| `/graph/subgraph`, `/graph/search` | pair or centred subgraph; node search |
| `/models/metrics`, `/curves`, `/errors`, `/gold`, `/grouped` | Model Lab data from stored predictions |
| `/formulations` | formulation list; 503 `data_unavailable` while no formulation records exist (IMPPAT blocked) |
| POST `/formulations/analyze`, `/formulations/optimize` | weighted risk; LP optimisation |
| `/reports/matrix.csv`, `pair.csv`, `pair.pdf`, `models.csv`, `evidence.csv` | exports (derived scores only) |

Errors: 404 `{error:"not_found"}`, 422 validation, 503 `{error:"data_unavailable", detail, hint}`. Every response carries `X-Research-Notice`. Full schemas: `/docs`.
