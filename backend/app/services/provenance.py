"""Which source built the knowledge graph (kg_meta.json: absent = original IMPPAT build)."""
import json

import pandas as pd

from app import config


def provenance() -> dict:
    """Which source built the knowledge graph. kg_meta.json says 'opendata_fallback' for the open-data build; absent = original IMPPAT build."""
    meta_p = config.PROCESSED / "kg_meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    src = meta.get("source", "imppat" if meta else "none")
    out = {"source": src, "meta": meta}
    cv = config.PROCESSED / "opendata" / "cyp_predictor_cv.csv"
    if src == "opendata_fallback":
        out["description"] = ("Open-data fallback, NOT IMPPAT: Wikidata/LOTUS (CC0) plant-compound occurrences; CYP inhibition from Veith 2009 "
                              "(experimental where the compound is present, otherwise a Random Forest prediction); no compound-target or P-gp layer. "
                              "Results are not comparable with the stored IMPPAT/SwissADME results.")
        if cv.exists():
            out["cyp_predictor_cv"] = pd.read_csv(cv).to_dict("records")
    elif src == "imppat":
        out["description"] = "IMPPAT 2.0 (CC BY-NC-ND 4.0) with SwissADME predictions."
    else:
        out["description"] = "No knowledge graph has been built on this computer."
    return out


def source_phrase(src: str) -> str:
    """Short wording for limitation text that must match how the labels were actually made."""
    if src == "opendata_fallback":
        return ("CYP inhibition comes from a Random Forest trained on Veith 2009 screening data (experimental labels where a compound was screened), "
                "not from lab measurements of these herbs' compounds")
    return "SwissADME-predicted enzyme inhibition (via IMPPAT), not lab measurements"
