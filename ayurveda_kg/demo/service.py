"""Demo logic as pure functions (the Streamlit app only renders their output). Local use only: it reads IMPPAT-derived tables whose licence
(CC BY-NC-ND) forbids redistribution, so the demo must not be hosted publicly."""
from dataclasses import dataclass

import pandas as pd

CAVEAT = ("Research risk score from predicted CYP inhibition by the herb's compounds versus the drug's known CYP substrate status. "
          "It is a mechanistic hypothesis with known false alarms (for example ginger with warfarin), not medical advice.")
SUGGEST_CAVEAT = ("Hypothesis-generating risk proxy, not a dosing recommendation. IMPPAT gives no proportions, so the baseline assumes equal parts across "
                  "all ingredients; only the scoped herbs are re-weighted and other ingredients stay fixed and unscored.")


@dataclass
class DemoData:
    nodes: dict
    edges: dict
    labels: pd.DataFrame          # silver labels: compound, drug, label, enzymes (ids with prefixes)
    cd_risk: pd.DataFrame         # out-of-fold compound-drug probability: compound, drug, p
    hd_risk: pd.DataFrame         # herb-drug: herb, drug, risk_rf, risk_silver, n_compounds
    gold: pd.DataFrame
    scope: dict
    uses: dict
    forms: pd.DataFrame

    @classmethod
    def load(cls):
        from ayurveda_kg import curated, phase5
        from ayurveda_kg.kg import load_tables
        from ayurveda_kg.scope import load_scope
        nodes, edges = load_tables("data/processed/kg")
        scope = load_scope()
        return cls(nodes, edges, pd.read_parquet("data/processed/labels/silver.parquet"),
                   pd.read_parquet("data/processed/phase5/compound_drug_risk.parquet"),
                   pd.read_parquet("data/processed/phase5/herb_drug_risk.parquet"), curated.load_gold(), scope,
                   phase5.load_uses(scope), phase5.load_formulation_records())


def list_herbs(d: DemoData) -> list[tuple[str, str]]:
    return sorted((h["imppat_name"], h.get("common") or h["imppat_name"]) for h in d.scope["herbs"])


def list_drugs(d: DemoData) -> list[str]:
    return sorted(x["name"] for x in d.scope["drugs"])


def risk_ranking(d: DemoData, drug: str, top=10) -> pd.DataFrame:
    r = d.hd_risk[d.hd_risk["drug"] == drug].sort_values(["risk_rf", "herb"], ascending=[False, True])
    return r[["herb", "risk_rf", "risk_silver", "n_compounds"]].head(top).reset_index(drop=True)


def _source(edges: pd.DataFrame, src: str, dst: str) -> str:
    if edges is None or not len(edges):
        return "n/a"
    m = edges[(edges["src"] == src) & (edges["dst"] == dst)]
    return str(m["source"].iloc[0]) if len(m) and "source" in m else "n/a"


def explain_pair(d: DemoData, herb: str, drug: str, top_n=5) -> dict:
    """Score, its rank, the compounds driving it, the CYP path with sources for each, and any published human study for the pair."""
    if herb not in {h for h, _ in list_herbs(d)}:
        return {"error": f"Unknown herb: {herb}"}
    if drug not in list_drugs(d):
        return {"error": f"Unknown drug: {drug}"}
    row = d.hd_risk[(d.hd_risk["herb"] == herb) & (d.hd_risk["drug"] == drug)]
    if row.empty:
        return {"error": f"No risk score for {herb} with {drug}."}
    row = row.iloc[0]
    same_drug = d.hd_risk[d.hd_risk["drug"] == drug]["risk_rf"]
    scores = {"risk_rf": float(row["risk_rf"]), "risk_silver": float(row["risk_silver"]), "n_compounds": int(row["n_compounds"]),
              "percentile_for_drug": float((same_drug <= row["risk_rf"]).mean()),
              "percentile_overall": float((d.hd_risk["risk_rf"] <= row["risk_rf"]).mean())}
    cids = d.edges["contains"].loc[d.edges["contains"]["src"] == f"herb:{herb}", "dst"]
    names = dict(zip(d.nodes["Compound"]["id"], d.nodes["Compound"]["name"]))
    drug_id = f"drug:{drug}"
    r = d.cd_risk[(d.cd_risk["drug"] == drug_id) & d.cd_risk["compound"].isin(set(cids))].sort_values(["p", "compound"], ascending=[False, True]).head(top_n)
    lab = d.labels[d.labels["drug"] == drug_id].set_index("compound")
    comps = []
    for c, p in zip(r["compound"], r["p"]):
        silver = int(lab.loc[c, "label"]) if c in lab.index else None
        enzymes = [e for e in str(lab.loc[c, "enzymes"]).split(";") if e] if c in lab.index else []
        paths, steps = [], []
        if silver == 1:
            for x in enzymes:
                steps.append({"herb": herb, "compound": names.get(c, c), "enzyme": x, "drug": drug,
                              "inhibitor_source": _source(d.edges.get("predicted_cyp_inhibitor"), c, f"gene:{x}"),
                              "substrate_source": _source(d.edges.get("substrate_of"), drug_id, f"gene:{x}")})
                paths.append(f"{herb} → {names.get(c, c)} → predicted inhibitor of {x} [{_source(d.edges.get('predicted_cyp_inhibitor'), c, f'gene:{x}')}]"
                             f" ← known substrate of {x} [{_source(d.edges.get('substrate_of'), drug_id, f'gene:{x}')}] ← {drug}")
        comps.append({"name": names.get(c, c), "p": float(p), "silver_label": silver, "enzymes": enzymes, "paths": paths, "path_steps": steps})
    g = d.gold[(d.gold["herb"] == herb) & (d.gold["drug"] == drug)]
    gold = [{k: r_[k] for k in ("pmid", "label", "mechanism", "evidence", "confidence", "citation", "finding")} for _, r_ in g.iterrows()]
    return {"herb": herb, "drug": drug, "scores": scores, "compounds": comps, "gold": gold, "caveat": CAVEAT}


EDGE_KINDS = {"contains": "contains", "modulates": "modulates", "predicted_cyp_inhibitor": "inhibitor", "predicted_pgp_substrate": "pgp",
              "targets": "targets", "substrate_of": "substrate", "non_substrate_of": "nonsub", "ddi": "ddi"}
_NODE_TABLES = (("Herb", "herb"), ("Compound", "compound"), ("Target", "gene"), ("Drug", "drug"))


def _edge_source(row, table: str) -> str:
    if table == "contains":
        return "IMPPAT"
    v = row.get("source", row.get("sources", ""))
    if isinstance(v, str):
        return v
    try:
        return "; ".join(map(str, v))
    except TypeError:
        return str(v)


def _graph_nodes(d: DemoData, only: set | None = None) -> dict:
    """id -> node dict for the four node types; `only` limits it to the given ids."""
    out = {}
    for table, typ in _NODE_TABLES:
        df = d.nodes.get(table)
        if df is None:
            continue
        for r in df.itertuples(index=False):
            if only is not None and r.id not in only:
                continue
            if typ == "gene":
                out[r.id] = {"id": r.id, "type": "gene", "label": r.symbol, "cyp": bool(getattr(r, "is_cyp", False))}
            elif typ == "herb":
                out[r.id] = {"id": r.id, "type": "herb", "label": r.name, "info": {"Common name": getattr(r, "common", "") or r.name}}
            elif typ == "drug":
                out[r.id] = {"id": r.id, "type": "drug", "label": r.name, "info": {"Class": getattr(r, "cls", "")}}
            else:
                out[r.id] = {"id": r.id, "type": "compound", "label": r.name, "info": {}}
    return out


def pair_graph(d: DemoData, herb: str, drug: str, top_n=12) -> dict:
    """The sub-graph behind one score: herb, its top compounds for this drug, the CYP enzymes they are predicted to block, and the drug's own enzymes.
    Edges on a real path (compound blocks an enzyme the drug is a substrate of) are flagged."""
    herb_id, drug_id = f"herb:{herb}", f"drug:{drug}"
    contains = d.edges["contains"]
    cids = set(contains.loc[contains["src"] == herb_id, "dst"])
    r = d.cd_risk[(d.cd_risk["drug"] == drug_id) & d.cd_risk["compound"].isin(cids)].sort_values(["p", "compound"], ascending=[False, True]).head(top_n)
    shown = list(r["compound"])
    p_of = dict(zip(r["compound"], r["p"]))
    lab = d.labels[d.labels["drug"] == drug_id].set_index("compound")["label"] if len(d.labels) else pd.Series(dtype=int)
    empty = pd.DataFrame(columns=["src", "dst", "source"])
    inhib, subs, nonsub = (d.edges.get(k, empty) for k in ("predicted_cyp_inhibitor", "substrate_of", "non_substrate_of"))
    inhib = inhib[inhib["src"].isin(shown)]
    drug_subs = subs[subs["src"] == drug_id]
    drug_non = nonsub[nonsub["src"] == drug_id]
    genes = set(inhib["dst"]) | set(drug_subs["dst"]) | set(drug_non["dst"])
    nodes = _graph_nodes(d, {herb_id, drug_id, *shown, *genes})
    for c in shown:
        n = nodes.get(c)
        if n:
            tag = {1: "Mechanistic hit", 0: "No mechanistic hit", -1: "Undetermined"}.get(int(lab[c]) if c in lab.index else None, "Not labelled")
            n["p"] = float(p_of[c])
            n["info"] = {"Model probability": f"{p_of[c]:.2f}", "Mechanistic label": tag}
    if herb_id in nodes:
        nodes[herb_id]["info"]["Compounds in IMPPAT"] = str(len(cids))
    edges = [{"s": herb_id, "t": c, "k": "contains", "src": "IMPPAT", "path": False} for c in shown]
    sub_genes = set(drug_subs["dst"])
    edges += [{"s": x.src, "t": x.dst, "k": "inhibitor", "src": str(x.source), "path": x.dst in sub_genes} for x in inhib.itertuples()]
    edges += [{"s": drug_id, "t": x.dst, "k": "substrate", "src": str(x.source), "path": False} for x in drug_subs.itertuples()]
    edges += [{"s": drug_id, "t": x.dst, "k": "nonsub", "src": str(x.source), "path": False} for x in drug_non.itertuples()]
    return _finish_graph(list(nodes.values()), edges, [herb_id, drug_id])


def full_graph(d: DemoData, herb: str | None = None, drug: str | None = None, layout_cache: str | None = "data/processed/kg/graph_layout.json") -> dict:
    """Every node and edge, with a fixed layout so the browser never has to run physics. Selected herb and drug are listed in `focus`."""
    nodes = _graph_nodes(d)
    edges = []
    for table, kind in EDGE_KINDS.items():
        df = d.edges.get(table)
        if df is None:
            continue
        for row in df.to_dict("records"):
            if row["src"] in nodes and row["dst"] in nodes:
                edges.append({"s": row["src"], "t": row["dst"], "k": kind, "src": _edge_source(row, table), "path": False})
    used = {e["s"] for e in edges} | {e["t"] for e in edges}
    nodes = {i: n for i, n in nodes.items() if i in used}
    pos = _cached_layout(list(nodes), [(e["s"], e["t"]) for e in edges], layout_cache)
    for i, n in nodes.items():
        n["x"], n["y"] = pos[i]
    return _finish_graph(list(nodes.values()), edges, [f"herb:{herb}", f"drug:{drug}"] if herb and drug else [])


def _cached_layout(ids: list, pairs: list, path: str | None) -> dict:
    """The layout takes about 40 s, so it is saved next to the graph tables and reused while the graph is unchanged."""
    import hashlib
    import json
    from pathlib import Path
    key = hashlib.sha1(("|".join(sorted(ids)) + str(len(pairs))).encode("utf-8")).hexdigest()
    f = Path(path) if path else None
    if f is not None and f.exists():
        saved = json.loads(f.read_text(encoding="utf-8"))
        if saved.get("key") == key:
            return {i: tuple(v) for i, v in saved["pos"].items()}
    pos = layout_positions(ids, pairs)
    if f is not None and f.parent.exists():
        f.write_text(json.dumps({"key": key, "pos": pos}), encoding="utf-8")
    return pos


def layout_positions(ids: list, pairs: list, scale=1800.0, seed=7) -> dict:
    """Force-directed positions in pixel units (computed once in Python; the browser then only draws)."""
    import networkx as nx
    g = nx.Graph()
    g.add_nodes_from(ids)
    g.add_edges_from(pairs)
    pos = nx.spring_layout(g, k=1.4 / max(len(ids), 1) ** 0.5, iterations=60, seed=seed)
    return {i: (round(float(x) * scale, 1), round(float(y) * scale, 1)) for i, (x, y) in pos.items()}


def _finish_graph(nodes: list, edges: list, focus: list) -> dict:
    from ayurveda_kg.demo.ui import clean_dashes
    ids = {n["id"] for n in nodes}
    for n in nodes:
        n["label"] = clean_dashes(n["label"])
        n["info"] = {clean_dashes(k): clean_dashes(v) for k, v in n.get("info", {}).items()}
    for e in edges:
        e["src"] = clean_dashes(e["src"])
    edges = [e for e in edges if e["s"] in ids and e["t"] in ids]
    return {"nodes": nodes, "edges": edges, "focus": [f for f in focus if f in ids]}


def formulation_choices(d: DemoData) -> pd.DataFrame:
    f = d.forms.copy()
    f["n_in_scope"] = f["in_scope"].map(lambda x: len(set(x)))
    f = f[f["n_in_scope"] >= 1]
    f["optimisable"] = f["n_in_scope"] >= 2
    return f[["id", "name", "kind", "n_ingredients", "n_in_scope", "optimisable"]].sort_values("name").reset_index(drop=True)


def suggest(d: DemoData, formulation_id: str, drugs: list[str], tau=0.8, lo_frac=0.5, hi_mult=2.0, objective="sum") -> dict:
    from ayurveda_kg.compose import optimise
    from ayurveda_kg.phase5 import build_problem
    row = d.forms[d.forms["id"] == formulation_id]
    if row.empty:
        return {"error": f"Unknown formulation: {formulation_id}"}
    if not drugs:
        return {"error": "Choose at least one drug."}
    if any(x not in list_drugs(d) for x in drugs):
        return {"error": "Unknown drug in selection."}
    f = row.iloc[0]
    herbs = list(dict.fromkeys(f["in_scope"]))
    base = {"formulation": f["name"], "id": formulation_id, "n_ingredients": int(f["n_ingredients"]), "caveat": SUGGEST_CAVEAT}
    if len(herbs) < 2:
        return {**base, "optimisable": False, "message": "This formulation has only one scoped herb, so there is nothing to re-weight."}
    p = build_problem(list(f["in_scope"]), int(f["n_ingredients"]), d.hd_risk, list(drugs), d.uses, "risk_rf")
    if pd.isna(p["risk"]).any():
        return {**base, "error": "No risk estimate for one of the herb-drug combinations."}
    r = optimise(p["risk"], p["w0"], A=p["A"], tau=tau, lo_frac=lo_frac, hi_mult=hi_mult, objective=objective)
    table = pd.DataFrame({"herb": p["herbs"], "baseline_share": r["w0"], "suggested_share": r["w"]})
    table["change"] = table["suggested_share"] / table["baseline_share"] - 1
    return {**base, "optimisable": True, "table": table, "risk_before": dict(zip(drugs, map(float, r["baseline_per_drug_risk"]))),
            "risk_after": dict(zip(drugs, map(float, r["per_drug_risk"]))), "objective_before": r["baseline_objective"],
            "objective_after": r["objective"], "min_coverage_ratio": r["min_coverage_ratio"], "flags": r["flags"],
            "fixed_ingredients": int(f["n_ingredients"]) - len(f["in_scope"]), "status": r["status"]}


def ask(retriever, question: str, client=None) -> dict:
    """Retrieve cited context and, if a model client is given, answer. Without a client it degrades to retrieval only."""
    from ayurveda_kg.rag.generate import answer
    items = retriever.retrieve(question)
    if client is None:
        return {"items": items, "answer": None, "note": "Retrieval only: no language model is connected."}
    return {"items": items, "answer": answer(question, items, client), "note": ""}


def build_retriever():
    """Heavy: loads the embedding model, index and graphs (a few seconds). Needs the processed RAG data to exist locally."""
    from ayurveda_kg import phase6
    sys_ = phase6.load_system()
    return phase6.retriever(sys_, "full")
