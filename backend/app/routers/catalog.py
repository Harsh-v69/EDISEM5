from __future__ import annotations

from fastapi import APIRouter, Query

from app.errors import not_found
from app.services import interaction as svc
from app.services.store import get_store, slug

router = APIRouter(tags=["catalog"])


@router.get("/herbs")
def herbs():
    s = get_store()
    out = []
    for h in s.scope["herbs"]:
        n = len(s.idx("contains").get(f"herb:{h['imppat_name']}", [])) if s.core_ready else None
        out.append({"id": slug(h["imppat_name"]), "name": h["imppat_name"], "common": h.get("common", ""), "aliases": h.get("aliases", []), "n_compounds": n})
    return {"items": sorted(out, key=lambda x: x["common"] or x["name"])}


@router.get("/drugs")
def drugs():
    s = get_store()
    out = []
    for d in s.scope["drugs"]:
        item = {"id": slug(d["name"]), "name": d["name"], "cls": d["cls"], "substrate_enzymes": None}
        if s.core_ready:
            item["substrate_enzymes"] = sorted(g[5:] for (x, g) in s.idx("sub") if x == f"drug:{d['name']}" and g[5:] in svc.CYP5)
        out.append(item)
    return {"items": sorted(out, key=lambda x: x["name"])}


@router.get("/herbs/{herb_id}/compounds")
def herb_compounds(herb_id: str, drug: str | None = Query(None, description="drug id; adds label and p(c, D) per compound")):
    s = get_store()
    herb = svc.herb_name(s, herb_id)
    svc.require_core(s)
    if drug:
        rows = svc.compound_rows(s, herb, svc.drug_name(s, drug))
        for r in rows:
            r["identifiers"] = _identifiers(s, r["compound_id"])
        return {"herb": herb, "drug": drug, "items": rows}
    cids = s.idx("contains").get(f"herb:{herb}", [])
    return {"herb": herb, "drug": None, "items": [{"compound_id": c, "name": s.idx("cname").get(c, c), "identifiers": _identifiers(s, c)} for c in cids]}


def _identifiers(s, cid):
    r = s.idx("crow").loc[cid]
    return {"inchikey": r.get("inchikey") or None, "pubchem_cid": r.get("pubchem_cid") or None, "chembl_id": r.get("chembl_id") or None, "smiles": r.get("smiles") or None}


@router.get("/compounds/{compound_id:path}/structure.svg")
def structure(compound_id: str):
    from fastapi.responses import Response
    s = get_store()
    svc.require_core(s)
    if compound_id not in s.idx("crow").index:
        raise not_found("compound", compound_id)
    smi = s.idx("crow").loc[compound_id].get("smiles")
    from rdkit import Chem
    from rdkit.Chem.Draw import rdMolDraw2D
    m = Chem.MolFromSmiles(smi) if isinstance(smi, str) and smi else None
    if m is None:
        raise not_found("molecular structure for compound", compound_id)
    d = rdMolDraw2D.MolDraw2DSVG(320, 240)
    d.DrawMolecule(m)
    d.FinishDrawing()
    return Response(d.GetDrawingText(), media_type="image/svg+xml")


@router.get("/compounds/{compound_id:path}")
def compound(compound_id: str):
    s = get_store()
    svc.require_core(s)
    if compound_id not in s.idx("crow").index:
        raise not_found("compound", compound_id)
    mod = s.edges["modulates"]
    t = mod[mod["src"] == compound_id]
    herbs = s.edges["contains"]
    herbs = herbs[herbs["dst"] == compound_id]
    inh = sorted(g[5:] for (c, g) in s.idx("inh") if c == compound_id)
    return {"compound_id": compound_id, "name": s.idx("cname").get(compound_id), "identifiers": _identifiers(s, compound_id), "has_structure": bool(_identifiers(s, compound_id)["smiles"]),
            "herbs": [{"herb": h[5:], "parts": p} for h, p in zip(herbs["src"], herbs["parts"])],
            "predicted_cyp_inhibition": inh, "targets": [{"gene": d[5:], "sources": src} for d, src in zip(t["dst"], t["sources"])][:300], "n_targets": len(t)}


CATEGORY_DEFINITIONS = {
    "computational_prediction": "Model or software prediction (for example SwissADME-style or in-house CYP inhibition predictions). A hypothesis, not a measurement.",
    "experimental_assay_data": "A measured in-vitro assay result (for example the Veith 2009 CYP inhibition screen).",
    "curated_database": "A relationship recorded by a curated database (ChEMBL metabolism, TDC substrate labels, DGIdb, DDInter).",
    "human_pharmacokinetic": "A human study measuring drug exposure (Cmax, AUC) with and without the herb.",
    "clinical_case_report": "A single-patient or small-series clinical report. Confounding is common.",
    "secondary_review": "A narrative review that summarises other studies.",
}


@router.get("/evidence")
def evidence_overview():
    import json
    from app import config
    s = get_store()
    rows = []
    if s.gold is not None:
        for r in s.gold.to_dict("records"):
            rows.append({**r, "label": int(r["label"]), "category": svc.EVIDENCE_CATEGORY.get(r["evidence"], "other"),
                         "herb_id": slug(r["herb"]), "drug_id": slug(r["drug"]),
                         "relationship": "herb–drug pharmacokinetic/pharmacodynamic interaction" if r["label"] else "no interaction found"})
    manifest = json.loads(config.MANIFEST_PATH.read_text(encoding="utf-8")) if config.MANIFEST_PATH.exists() else {}
    sources: dict[str, dict] = {}
    for k, v in manifest.items():
        base = k.split("_")[0] + "_" + (k.split("_")[1] if k.startswith(("tdc", "text")) else "")
        e = sources.setdefault(base.rstrip("_"), {"source": base.rstrip("_"), "licence": v.get("licence"), "files": 0, "first_fetched": v.get("fetched_at")})
        e["files"] += 1
    return {"records": rows, "n_records": len(rows), "categories": CATEGORY_DEFINITIONS, "data_sources": sorted(sources.values(), key=lambda x: x["source"]),
            "gaps": ["The gold set has 12 pairs and is pending expert review.", "No in-vitro or animal herb–drug studies are curated yet.",
                     "Contradictory evidence is flagged per pair when a study conflicts with the mechanistic score."]}
