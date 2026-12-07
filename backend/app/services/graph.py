"""Cytoscape-ready subgraphs. Every edge is a stored relationship (a row in an engine edge table, or a curated gold-set study);
nothing is inferred or aggregated for display. Each edge carries its source string and an evidence class."""
from __future__ import annotations

from app.errors import not_found
from app.services import interaction as svc
from app.services.store import DataStore

EDGE_LABEL = {"contains": "contains", "predicted_cyp_inhibitor": "CYP inhibitor", "substrate_of": "substrate of", "non_substrate_of": "verified non-substrate of",
              "targets": "targets", "modulates": "modulates", "study": "studied pair"}


def evidence_class(edge_type: str, source: str) -> str:
    if edge_type == "study":
        return "literature_study"
    if edge_type == "predicted_cyp_inhibitor":
        return "experimental_assay_data" if "experimental" in source.lower() else "computational_prediction"
    return "curated_database"


class Builder:
    def __init__(self):
        self.nodes, self.edges = {}, {}

    def node(self, nid, label, ntype, **attrs):
        self.nodes.setdefault(nid, {"id": nid, "label": label, "type": ntype, **attrs})

    def edge(self, s, t, etype, source="", **attrs):
        eid = f"{s}|{etype}|{t}"
        self.edges.setdefault(eid, {"id": eid, "source": s, "target": t, "type": etype, "label": EDGE_LABEL.get(etype, etype), "source_db": source,
                                    "evidence_class": evidence_class(etype, source), **attrs})

    def out(self, meta):
        return {"nodes": list(self.nodes.values()), "edges": list(self.edges.values()), **meta}


def _gene_node(b, g):
    b.node(g, g[5:], "Target", is_cyp=g[5:].startswith("CYP"))


def pair_graph(store: DataStore, herb_id: str, drug_id: str, max_compounds: int) -> dict:
    a = svc.analyze(store, herb_id, drug_id)
    herb, drug = a["herb"]["name"], a["drug"]["name"]
    hid, did = f"herb:{herb}", f"drug:{drug}"
    b = Builder()
    b.node(hid, a["herb"]["common"] or herb, "Herb")
    b.node(did, drug, "Drug", cls=a["drug"]["cls"])
    shown = a["compounds"][:max_compounds]
    for c in shown:
        b.node(c["compound_id"], c["name"], "Compound", p=c["p"], silver_label=c["label"])
        b.edge(hid, c["compound_id"], "contains", "Wikidata/IMPPAT occurrence")
    inh = store.idx("inh")
    shown_ids = {c["compound_id"] for c in shown}
    for (cc, g), src in inh.items():
        if cc in shown_ids:
            _gene_node(b, g)
            b.edge(cc, g, "predicted_cyp_inhibitor", src)
    for (d, g), src in store.idx("sub").items():
        if d == did and g[5:] in svc.CYP5:
            _gene_node(b, g)
            b.edge(did, g, "substrate_of", src)
    for (d, g), src in store.idx("non").items():
        if d == did and g[5:] in svc.CYP5:
            _gene_node(b, g)
            b.edge(did, g, "non_substrate_of", src)
    for e in a["evidence"]["records"]:
        sid = f"study:{e['pmid']}"
        b.node(sid, f"PMID {e['pmid']}", "Evidence", citation=e["citation"], finding=e["finding"], category=e["category"], study_label=e["label"], confidence=e["confidence"])
        b.edge(sid, hid, "study", f"PMID {e['pmid']}", study_label=e["label"])
        b.edge(sid, did, "study", f"PMID {e['pmid']}", study_label=e["label"])
    return b.out({"mode": "pair", "truncated": len(a["compounds"]) > len(shown), "n_compounds_total": len(a["compounds"])})


def center_graph(store: DataStore, center: str, limit: int) -> dict:
    """One hop around any node id (herb:, cpd:, gene:, drug:) over the stored edge tables."""
    svc.require_core(store)
    known = {nid for df in store.nodes.values() for nid in df["id"]}
    if center not in known:
        raise not_found("graph node", center)
    names = {nid: n for df in store.nodes.values() for nid, n in zip(df["id"], df["name"] if "name" in df else df["symbol"])}
    typ = {nid: t for t, df in store.nodes.items() for nid in df["id"]}
    b = Builder()
    b.node(center, names.get(center, center), typ[center])
    n = 0
    for et, df in store.edges.items():
        if et in ("ddi", "modulates") or df.empty:
            continue
        src_col = "source" if "source" in df.columns else "sources"
        for part in (df[df["src"] == center], df[df["dst"] == center]):
            for r in part.head(limit).itertuples():
                other = r.dst if r.src == center else r.src
                b.node(other, names.get(other, other), typ.get(other, "?"))
                b.edge(r.src, r.dst, et, str(getattr(r, src_col, "")))
                n += 1
    return b.out({"mode": "center", "truncated": n >= limit, "center": center})


def search(store: DataStore, q: str, limit=15) -> list[dict]:
    svc.require_core(store)
    q = q.strip().lower()
    out = []
    if len(q) < 2:
        return out
    for t, df in store.nodes.items():
        col = "symbol" if t == "Target" else "name"
        hit = df[df[col].str.lower().str.contains(q, regex=False, na=False)].head(limit)
        out += [{"id": i, "label": n, "type": t} for i, n in zip(hit["id"], hit[col])]
    return out[:limit * 2]
