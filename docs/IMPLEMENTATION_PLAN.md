# Implementation plan and status

| Phase | Work | Status |
|---|---|---|
| A | Audit, baseline tests | done (248 pass, 27 skip) |
| B | Dataset and licence audit | done for reachable sources; IMPPAT blocked (B-001) |
| B2 | Open-data fallback KG, labels, out-of-fold risk, model evaluation | done (D-006) as a stopgap; superseded 2026-12-08 by the user-supplied IMPPAT build (D-011) |
| C | FastAPI adapter: health, overview, catalog, compounds, interaction, evidence, graph, models, formulations, reports | done, 36 tests |
| D | React pages: Overview, Interaction, Compounds, Graph, Evidence, Model Lab, Formulation Lab, Reports | done, 9 tests, production build passes |
| E | Integration with real data, UI verified in a browser | done for all pages |
| F | Test and fix | done; remaining gaps in `KNOWN_LIMITATIONS.md` |
| G | Documentation | this folder |
| H | Extra experiments, CellGemma assessment | assessment written; no CellGemma outputs exist; extra experiments in `research/EXPERIMENTAL_RESULTS.md` |
| I | Literature review and paper | outline and gap analysis with unverified citations marked; no draft claims beyond measured results |

Not built (stated, not hidden): Jivha/Nadi constitution assessment, classical-text search page, induction/pharmacodynamic mechanisms, MLflow.
