"""OPEN-DATA FALLBACK adapter (documented in docs/DECISION_LOG.md D-006 and docs/BLOCKERS.md B-001).

Why it exists: IMPPAT (the original herb/compound/SwissADME source) began refusing scripted access behind a Cloudflare challenge. This module
does NOT circumvent that. It builds the same knowledge-graph tables from lawful open sources instead:

  herb -> compounds        Wikidata 'found in taxon' (P703), the LOTUS-fed occurrence data, CC0, every row keeps its Wikidata item
  compound CYP inhibition  (a) experimental label where the compound is in Veith et al. 2009 (PubChem AID 1851, via TDC), else
                           (b) a Random Forest trained on those experimental labels (a PREDICTION, source recorded per edge)
  drug side                unchanged: ChEMBL metabolism, TDC Carbon-Mangels, DGIdb, DDInter, curated supplement

Consequences stated plainly: labels differ from the IMPPAT/SwissADME ones, so the stored October results are NOT reproduced by this data;
the CYP predictor and the downstream risk model both read compound fingerprints, so downstream skill is partly circular (see D-006);
there is no compound-target (`modulates`) or P-gp layer. Nothing here is synthetic: every compound and label traces to a public record.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ayurveda_kg.ingest.fetch import UA, fetch
from ayurveda_kg.manifest import add_entry
from ayurveda_kg.scope import load_scope

MANIFEST = "data/manifest.json"
RAW = Path("data/raw/opendata")
WD_LICENCE = "Wikidata CC0 1.0"
VEITH_LICENCE = "TDC / Veith et al. 2009 (PubChem AID 1851, public domain data); cite both"
CYPS = {"CYP1A2": 4259573, "CYP2C19": 4259576, "CYP2C9": 4259577, "CYP2D6": 4259580, "CYP3A4": 4259582}
SRC_EXPERIMENTAL = "Veith 2009 experimental (PubChem AID 1851 via TDC)"
SRC_PREDICTED = "EDISEM5 Random Forest trained on Veith 2009 (prediction)"
SPARQL = "https://query.wikidata.org/sparql"


def binomials(herb: dict) -> list[str]:
    names = [herb["imppat_name"], *herb.get("aliases", [])]
    return [n for n in names if re.fullmatch(r"[A-Z][a-z]+ [a-z\-]+", n)]


def wikidata_query(names: list[str]) -> str:
    values = " ".join(f'"{n}"' for n in names)
    return ("SELECT ?c ?cLabel ?inchikey ?smiles ?cid WHERE { VALUES ?name { " + values + " } ?t wdt:P225 ?name . "
            "?c wdt:P703 ?t ; wdt:P235 ?inchikey . OPTIONAL { ?c wdt:P2017 ?s1 } OPTIONAL { ?c wdt:P233 ?s2 } OPTIONAL { ?c wdt:P662 ?cid } "
            "BIND(COALESCE(?s1, ?s2) AS ?smiles) SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } }")


def fetch_wikidata(delay=2.0) -> dict:
    """One cached SPARQL result per scoped herb (raw JSON kept, manifest-tracked). Idempotent."""
    import requests
    out = {}
    for h in load_scope()["herbs"]:
        dest = RAW / "wikidata" / f"{re.sub(r'[^a-z0-9]+', '_', h['imppat_name'].lower())}.json"
        if not (dest.exists() and dest.stat().st_size > 0):
            for attempt in range(1, 6):                       # transient 429/5xx from the public endpoint: back off, never hammer
                time.sleep(delay * attempt)
                r = requests.get(SPARQL, params={"query": wikidata_query(binomials(h)), "format": "json"}, headers={"User-Agent": UA}, timeout=120)
                if r.status_code not in (429, 500, 502, 503, 504):
                    break
            r.raise_for_status()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(r.content)
            add_entry(MANIFEST, f"wikidata_{h['imppat_name']}", dest, f"{SPARQL}?query=<found-in-taxon for {', '.join(binomials(h))}>", WD_LICENCE)
        out[h["imppat_name"]] = dest
    return out


def parse_wikidata(path) -> list[dict]:
    rows = {}
    for b in json.loads(Path(path).read_text(encoding="utf-8"))["results"]["bindings"]:
        g = lambda k: b.get(k, {}).get("value", "")
        qid = g("c").rsplit("/", 1)[-1]
        label = g("cLabel")
        rows.setdefault(g("inchikey"), {"inchikey": g("inchikey"), "wikidata": qid, "name": "" if re.fullmatch(r"Q\d+", label) else label,
                                        "smiles": g("smiles"), "cid": g("cid")})
    return list(rows.values())


def fetch_veith() -> dict:
    out = {}
    for cyp, i in CYPS.items():
        out[cyp] = fetch(f"https://dataverse.harvard.edu/api/access/datafile/{i}", f"data/raw/tdc_cyp_inhibition/{cyp}_inhibition_veith.tab",
                         name=f"tdc_{cyp}_veith", licence=VEITH_LICENCE, manifest_path=MANIFEST, delay=1.0)
    return out


def load_veith(raw="data/raw/tdc_cyp_inhibition") -> dict:
    """{cyp: DataFrame[Drug_ID, Drug(smiles), Y]} experimental inhibitor (1) / non-inhibitor (0) labels."""
    return {c: pd.read_csv(Path(raw) / f"{c}_inhibition_veith.tab", sep="\t") for c in CYPS}


def canonical_key(smiles: str) -> str | None:
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    m = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) and smiles.strip() else None
    return Chem.MolToInchiKey(m).split("-")[0] if m is not None else None      # connectivity layer: ignores stereo, so enantiomers match


def predict_cyp(compounds: pd.DataFrame, veith: dict, nbits=2048, seed=0, n_estimators=300) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (edges, model_report). edges: compound id -> CYP, inhibitor, with the source per edge (experimental where available).
    The report holds 5-fold cross-validated AUROC of the predictor on the experimental data (scaffold-agnostic, random folds: optimistic)."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    from ayurveda_kg.features import morgan_fingerprints

    cfp, bad = morgan_fingerprints(list(compounds["smiles"]), nbits=nbits)
    valid = cfp.sum(axis=1) > 0
    ckeys = [canonical_key(s) if v else None for s, v in zip(compounds["smiles"], valid)]
    rows, report = [], []
    for cyp, df in veith.items():
        df = df.dropna(subset=["Drug", "Y"])
        fp, _ = morgan_fingerprints(list(df["Drug"]), nbits=nbits)
        keep = fp.sum(axis=1) > 0
        X, y = fp[keep], df["Y"].to_numpy()[keep].astype(int)
        keys = [canonical_key(s) for s in df["Drug"][keep]]
        aucs = []
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(X, y):
            m = RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=seed, min_samples_leaf=1).fit(X[tr], y[tr])
            aucs.append(roc_auc_score(y[te], m.predict_proba(X[te])[:, 1]))
        model = RandomForestClassifier(n_estimators=n_estimators, n_jobs=-1, random_state=seed).fit(X, y)
        report.append({"cyp": cyp, "n_train": int(len(y)), "positive_rate": float(y.mean()), "cv_auroc_mean": float(np.mean(aucs)), "cv_auroc_std": float(np.std(aucs))})
        exp = {}
        for k, v in zip(keys, y):
            if k:
                exp[k] = max(exp.get(k, 0), int(v))
        proba = np.zeros(len(compounds))
        if valid.any():
            proba[valid] = model.predict_proba(cfp[valid])[:, 1]
        for cid, ok, k, p in zip(compounds["id"], valid, ckeys, proba):
            if not ok:
                continue
            if k in exp:
                if exp[k] == 1:
                    rows.append({"src": cid, "dst": f"gene:{cyp}", "source": SRC_EXPERIMENTAL})
            elif p >= 0.5:
                rows.append({"src": cid, "dst": f"gene:{cyp}", "source": SRC_PREDICTED})
    return pd.DataFrame(rows, columns=["src", "dst", "source"]), pd.DataFrame(report)


def build_opendata_kg(out_dir="data/processed/kg", scope_path="config/scope.yaml", report_path="docs/kg_report_opendata.md") -> dict:
    """Assemble the KG tables from the open sources and save them where the rest of the engine expects them.
    Fails (does not guess) if any required raw file is missing. Re-running is deterministic (fixed seeds)."""
    from ayurveda_kg import build, curated, kg, report, resolve, validate

    scope = load_scope(scope_path)
    herbs = resolve.herb_table(scope)
    herb_id = dict(zip(herbs["name"], herbs["id"]))
    occ, comp = [], {}
    for h in scope["herbs"]:
        path = RAW / "wikidata" / f"{re.sub(r'[^a-z0-9]+', '_', h['imppat_name'].lower())}.json"
        for r in parse_wikidata(path):
            comp.setdefault(r["inchikey"], r)
            occ.append({"src": herb_id[h["imppat_name"]], "dst": f"cpd:{r['inchikey']}", "parts": "", "n_refs": 1})
    compounds = pd.DataFrame([{"id": f"cpd:{k}", "name": v["name"] or f"unnamed ({k[:8]})", "inchikey": k, "smiles": v["smiles"],
                               "pubchem_cid": v["cid"], "chembl_id": "", "phy_ids": [v["wikidata"]], "n_merged": 1, "synonyms": [],
                               "wikidata": v["wikidata"]} for k, v in sorted(comp.items())])
    contains = pd.DataFrame(occ, columns=["src", "dst", "parts", "n_refs"]).drop_duplicates(["src", "dst"])
    cyp_edges, cyp_report = predict_cyp(compounds, load_veith())
    has_smiles = compounds["smiles"].map(lambda s: isinstance(s, str) and bool(s.strip()) and canonical_key(s) is not None)
    compounds = compounds.assign(has_adme=has_smiles.to_numpy())      # 'has predictions' = a valid structure to predict from

    ids, id_to_parent, met_rows, aliases = build.load_chembl()
    drugs, unresolved = resolve.resolve_drugs(scope, ids, aliases)
    dg = pd.read_csv("data/raw/dgidb/interactions.tsv", sep="\t", dtype=str, na_values=["NULL"])
    import glob
    dd = pd.concat([pd.read_csv(p, dtype=str) for p in sorted(glob.glob("data/raw/ddinter/*.csv"))])
    tdc_pos, tdc_neg = build.tdc_edges(build.load_tdc(), drugs)
    empty = lambda *c: pd.DataFrame(columns=list(c))
    edges = {"contains": contains, "modulates": empty("src", "dst", "sources"), "predicted_cyp_inhibitor": cyp_edges,
             "predicted_pgp_substrate": empty("src", "dst", "source"), "targets": build.dgidb_edges(dg, drugs),
             "substrate_of": build.merge_edge_sources(build.metabolism_edges(met_rows, id_to_parent, drugs), tdc_pos,
                                                      curated.load_substrate_supplement("data/curated/substrate_supplement.csv", drugs)),
             "non_substrate_of": tdc_neg, "ddi": build.ddi_edges(dd, drugs)}
    nodes = {"Herb": herbs, "Compound": compounds, "Drug": drugs, "Target": build.target_nodes(list(edges.values()))}
    problems = validate.validate_all(nodes, edges, scope)
    kg.save_tables(nodes, edges, out_dir)
    pdir = Path("data/processed/opendata")
    pdir.mkdir(parents=True, exist_ok=True)
    cyp_report.to_csv(pdir / "cyp_predictor_cv.csv", index=False)
    meta = {"source": "opendata_fallback", "compounds_crawled": len(compounds), "compounds_expected": len(compounds), "problems": problems,
            "n_experimental_cyp_edges": int((cyp_edges["source"] == SRC_EXPERIMENTAL).sum()),
            "n_predicted_cyp_edges": int((cyp_edges["source"] == SRC_PREDICTED).sum()), "drugs_without_chembl": unresolved}
    Path("data/processed/kg_meta.json").write_text(json.dumps({k: v for k, v in meta.items() if k != "problems"}), encoding="utf-8")
    note = ("\n> **Open-data fallback build** (not IMPPAT): Wikidata/LOTUS compounds, CYP inhibition from Veith 2009 (experimental where the compound is "
            "present, otherwise an in-house Random Forest prediction). See docs/DECISION_LOG.md D-006.\n")
    Path(report_path).write_text(report.make_report(nodes, edges, meta).replace("\n## Node counts", note + "\n## Node counts", 1), encoding="utf-8")
    return {"nodes": {k: len(v) for k, v in nodes.items()}, "edges": {k: len(v) for k, v in edges.items()}, **meta,
            "cyp_predictor_cv": cyp_report.to_dict("records")}


if __name__ == "__main__":
    r = build_opendata_kg()
    print(json.dumps({k: v for k, v in r.items() if k != "problems"}, indent=1, default=str))
    print(f"{len(r['problems'])} validation problems")
    for p in r["problems"][:40]:
        print(" -", p)
