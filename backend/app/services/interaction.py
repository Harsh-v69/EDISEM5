"""Herb-drug pair analysis. Every number comes from the engine's stored tables; this module only assembles them.

Five concepts are returned as SEPARATE blocks and never merged into one number:
mechanistic score, model research risk, percentile, evidence, uncertainty.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from app import config
from app.errors import not_found, unavailable
from app.services.provenance import provenance
from app.services.store import DataStore

CYP5 = ("CYP1A2", "CYP2C9", "CYP2C19", "CYP2D6", "CYP3A4")
def limitations(source: str) -> list[str]:
    from app.services.provenance import source_phrase
    out = [f"Both scores rest on predicted enzyme inhibition: {source_phrase(source)}."] + _LIMITS
    if source == "opendata_fallback":
        out.append("Circularity: the CYP predictor and the risk model both read compound fingerprints, so their close agreement is partly built in "
                   "and is not independent evidence. This build is not comparable with the stored IMPPAT results.")
    return out


_LIMITS = [
    "Neither score models dose, absorption or compound abundance; every compound counts equally (the sources hold no abundance data).",
    "The research risk is a model's reproduction of a rule-made label, not a probability of a real interaction.",
    "Only CYP1A2, CYP2C9, CYP2C19, CYP2D6 and CYP3A4 inhibition is modelled. Transporters, induction and pharmacodynamic effects are not.",
    "A high score does not establish a clinical interaction and a low score does not establish safety. Known false alarm: ginger with warfarin.",
]
# Evidence categories in the curated gold set -> the category vocabulary of the brief. Categories are never interchangeable.
EVIDENCE_CATEGORY = {"human_crossover_pk": "human_pharmacokinetic", "human_patient_pk": "human_pharmacokinetic",
                     "case_report": "clinical_case_report", "review": "secondary_review"}


def herb_name(store: DataStore, herb_id: str) -> str:
    h = store.herb_by_slug.get(herb_id)
    if not h:
        raise not_found("herb", herb_id)
    return h["imppat_name"]


def drug_name(store: DataStore, drug_id: str) -> str:
    d = store.drug_by_slug.get(drug_id)
    if not d:
        raise not_found("drug", drug_id)
    return d["name"]


def require_core(store: DataStore):
    if not store.core_ready:
        raise unavailable("The knowledge graph, labels and risk tables",
                          "Place the built data/processed folder in the project (see docs/BLOCKERS.md), or rebuild it with the steps in the README.")


def bootstrap_ci(values: np.ndarray, n=2000, seed=0, level=0.95):
    """Percentile bootstrap of the MEAN over compounds. It measures how much the herb average depends on which compounds it has,
    NOT how likely the model is to be right and NOT clinical confidence."""
    if len(values) < 2:
        return None
    rng = np.random.default_rng(seed)
    means = values[rng.integers(0, len(values), (n, len(values)))].mean(axis=1)
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))


def gold_rows(store: DataStore, herb: str, drug: str) -> list[dict]:
    if store.gold is None:
        return []
    g = store.gold[(store.gold["herb"] == herb) & (store.gold["drug"] == drug)]
    return [{"pmid": r["pmid"], "label": int(r["label"]), "mechanism": r["mechanism"], "evidence": r["evidence"],
             "category": EVIDENCE_CATEGORY.get(r["evidence"], "other"), "confidence": r["confidence"], "citation": r["citation"],
             "finding": r["finding"], "verification": r["verification"]} for _, r in g.iterrows()]


def compound_rows(store: DataStore, herb: str, drug: str) -> list[dict]:
    idx, drug_id = store.idx, f"drug:{drug}"
    cids = idx("contains").get(f"herb:{herb}", [])
    n_comp = len(cids)
    rows = []
    for c in cids:
        key = (c, drug_id)
        lab = idx("lab").loc[key] if key in idx("lab").index else None
        label = int(lab["label"]) if lab is not None else None
        enzymes = [e for e in str(lab["enzymes"]).split(";") if e] if lab is not None else []
        p = float(idx("cd")[key]) if key in idx("cd").index else None
        steps = [{"enzyme": e, "inhibitor_source": idx("inh").get((c, f"gene:{e}"), "n/a"),
                  "substrate_source": idx("sub").get((drug_id, f"gene:{e}"), "n/a")} for e in enzymes] if label == 1 else []
        crow = idx("crow").loc[c]
        rows.append({"compound_id": c, "name": idx("cname").get(c, c), "label": label, "label_name": {1: "positive", 0: "negative", -1: "unknown", None: "unknown"}[label],
                     "shared_enzymes": enzymes, "p": p, "contribution": (p / n_comp) if (p is not None and n_comp) else None,
                     "has_adme": bool(crow.get("has_adme", False)), "paths": steps})
    rows.sort(key=lambda r: (-(r["p"] if r["p"] is not None else -1), r["compound_id"]))   # same tie-break as the engine (compound id)
    return rows


def analyze(store: DataStore, herb_id: str, drug_id: str) -> dict:
    require_core(store)
    herb, drug = herb_name(store, herb_id), drug_name(store, drug_id)
    comps = compound_rows(store, herb, drug)
    n = len(comps)
    n_pos = sum(c["label"] == 1 for c in comps)
    n_neg = sum(c["label"] == 0 for c in comps)
    n_unk = n - n_pos - n_neg
    labelled = n_pos + n_neg

    # --- mechanistic score: engine definition; blank (None), never 0, when nothing is labelled ---
    m = store.mech[(store.mech["herb"] == herb) & (store.mech["drug"] == drug)]
    mech_val = None
    if len(m) and int(m.iloc[0]["n_labelled"]) > 0:
        mech_val = float(m.iloc[0]["frac_pos"])

    # --- research risk and percentile (engine tables) ---
    row = store.hd_risk[(store.hd_risk["herb"] == herb) & (store.hd_risk["drug"] == drug)]
    risk = float(row.iloc[0]["risk_rf"]) if len(row) else None
    same = store.hd_risk[store.hd_risk["drug"] == drug]["risk_rf"]
    pct = rank = None
    if risk is not None:
        pct = float((same <= risk).mean())                       # engine definition (ayurveda_kg.demo.service.explain_pair)
        rank = int((same > risk).sum()) + 1
    ps = np.array([c["p"] for c in comps if c["p"] is not None], float)
    recomputed = float(ps.mean()) if len(ps) else None
    ci = bootstrap_ci(ps)

    # --- drug side: enzymes that clear the drug ---
    did = f"drug:{drug}"
    sub = sorted(g[5:] for (d, g), _ in store.idx("sub").items() if d == did and g[5:] in CYP5)
    non = sorted(g[5:] for (d, g), _ in store.idx("non").items() if d == did and g[5:] in CYP5 and g[5:] not in sub)

    evidence = gold_rows(store, herb, drug)
    status = "no_study_in_curated_set"
    if evidence:
        status = "interaction_reported" if any(e["label"] == 1 for e in evidence) else "no_interaction_found"
    contradictory = bool(evidence) and mech_val is not None and ((mech_val >= 0.5 and all(e["label"] == 0 for e in evidence)) or
                                                                   (mech_val == 0 and all(e["label"] == 1 and e["mechanism"] == "PK" for e in evidence)))
    missing = []
    if not sub:
        missing.append(f"{drug} has no known substrate relationship with the five modelled CYP enzymes, so the mechanistic rule cannot flag it.")
    if n_unk:
        missing.append(f"{n_unk} of {n} compounds are unlabelled (undetermined), and are excluded from the mechanistic score, not counted as negatives.")
    no_adme = sum(not c["has_adme"] for c in comps)
    if no_adme:
        missing.append(f"{no_adme} compounds have no SwissADME predictions at all.")
    if not evidence:
        missing.append("No published study for this pair is in the curated 12-pair gold set. That does not mean none exists.")

    return {
        "interaction_id": f"{herb_id}--{drug_id}", "herb": {"id": herb_id, "name": herb, "common": store.herb_by_slug[herb_id].get("common", "")},
        "drug": {"id": drug_id, "name": drug, "cls": store.drug_by_slug[drug_id]["cls"], "substrate_enzymes": sub, "non_substrate_enzymes": non},
        "mechanistic": {"value": mech_val, "n_positive": n_pos, "n_negative": n_neg, "n_unknown": n_unk, "n_compounds": n,
                        "available": mech_val is not None,
                        "note": "Share of labelled compounds that trip the rule. Unavailable (not zero) when no compound is labelled."},
        "research_risk": {"value": risk, "recomputed_mean": recomputed, "n_compounds": n, "available": risk is not None, "model": "Random Forest, out-of-fold",
                          "note": "Mean out-of-fold Random Forest probability that a compound's rule label is 1. It is NOT a probability of a real interaction."},
        "percentile": {"value": pct, "rank": rank, "n_herbs": int(len(same)),
                       "note": f"Share of the {len(same)} scoped herbs whose research risk for {drug} is less than or equal to this herb's."},
        "evidence": {"status": status, "records": evidence, "contradictory": contradictory,
                     "note": "Curated literature gold set only (12 pairs, pending expert review). Separate from both scores."},
        "uncertainty": {"method": "bootstrap over the herb's compounds", "ci95": list(ci) if ci else None,
                        "std_across_compounds": float(ps.std(ddof=1)) if len(ps) > 1 else None,
                        "labelled_fraction": (labelled / n) if n else None,
                        "note": "Spread of the herb average across its compounds. Not clinical confidence and not model calibration."},
        "math": {"mechanistic": f"{n_pos} / ({n_pos} + {n_neg}) = " + (f"{mech_val:.3f}" if mech_val is not None else "unavailable (no labelled compounds)"),
                 "research_risk": f"(1 / {n}) × Σ p(c, {drug}) = " + (f"{recomputed:.3f}" if recomputed is not None else "unavailable"),
                 "percentile": f"{int((same <= risk).sum()) if risk is not None else 0} of {len(same)} herbs ≤ this herb's risk"},
        "compounds": comps, "missing_information": missing, "limitations": limitations(provenance()["source"]), "notice": config.NOTICE,
    }


def evidence_for_pair(store: DataStore, herb_id: str, drug_id: str) -> dict:
    a = analyze(store, herb_id, drug_id)
    herb, drug = a["herb"]["name"], a["drug"]["name"]
    chain = []
    for c in a["compounds"]:
        for p in c["paths"]:
            chain.append({"compound": c["name"], "enzyme": p["enzyme"], "inhibition_source": p["inhibitor_source"],
                          "inhibition_category": "computational_prediction", "substrate_source": p["substrate_source"],
                          "substrate_category": "curated_database"})
    return {"interaction_id": a["interaction_id"], "herb": herb, "drug": drug, "status": a["evidence"]["status"],
            "studies": a["evidence"]["records"], "mechanistic_chain": chain[:200], "n_chain_total": len(chain),
            "contradictory": a["evidence"]["contradictory"], "missing_information": a["missing_information"], "notice": config.NOTICE}
