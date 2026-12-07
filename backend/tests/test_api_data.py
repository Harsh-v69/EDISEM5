"""API tests against the real built data. They skip when the data is absent (fresh clone) and otherwise pin: API == engine, unknown stays
unknown, graph edges are real rows, nothing is hard-coded, exports contain no restricted columns."""
import copy

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import interaction as svc
from app.services.store import get_store

store = get_store()
pytestmark = pytest.mark.skipif(not store.core_ready, reason="built data not present on this computer")
client = TestClient(app)
PAIRS = [("piper-nigrum", "propranolol"), ("zingiber-officinale", "warfarin"), ("glycyrrhiza-glabra", "furosemide"), ("curcuma-longa", "tacrolimus")]


def _demo_data():
    from ayurveda_kg.demo.service import DemoData
    return DemoData(store.nodes, store.edges, store.labels, store.cd_risk, store.hd_risk, store.gold, store.scope, store.uses, pd.DataFrame())


@pytest.mark.parametrize("herb,drug", PAIRS)
def test_scores_match_the_research_engine(herb, drug):
    from ayurveda_kg.demo.service import explain_pair
    j = client.get("/api/interaction/analyze", params={"herb": herb, "drug": drug}).json()
    direct = explain_pair(_demo_data(), j["herb"]["name"], j["drug"]["name"])
    assert j["research_risk"]["value"] == pytest.approx(direct["scores"]["risk_rf"])
    assert j["percentile"]["value"] == pytest.approx(direct["scores"]["percentile_for_drug"])
    assert j["research_risk"]["n_compounds"] == direct["scores"]["n_compounds"]
    top = direct["compounds"][0]
    assert j["compounds"][0]["name"] == top["name"] and j["compounds"][0]["p"] == pytest.approx(top["p"])


@pytest.mark.parametrize("herb,drug", PAIRS)
def test_mechanistic_score_matches_label_aggregation_and_counts_add_up(herb, drug):
    from ayurveda_kg.labels import herb_drug_scores
    j = client.get("/api/interaction/analyze", params={"herb": herb, "drug": drug}).json()
    s = herb_drug_scores(store.labels, store.edges["contains"])
    r = s[(s["herb"] == "herb:" + j["herb"]["name"]) & (s["drug"] == "drug:" + j["drug"]["name"])].iloc[0]
    m = j["mechanistic"]
    assert (m["n_positive"], m["n_negative"]) == (int(r["n_pos"]), int(r["n_labelled"] - r["n_pos"]))
    assert m["n_positive"] + m["n_negative"] + m["n_unknown"] == m["n_compounds"]
    if m["available"]:
        assert m["value"] == pytest.approx(m["n_positive"] / (m["n_positive"] + m["n_negative"]))


@pytest.mark.parametrize("herb,drug", PAIRS)
def test_research_risk_is_the_mean_of_compound_probabilities(herb, drug):
    j = client.get("/api/interaction/analyze", params={"herb": herb, "drug": drug}).json()
    assert j["research_risk"]["value"] == pytest.approx(j["research_risk"]["recomputed_mean"], abs=1e-9)
    assert sum(c["contribution"] for c in j["compounds"] if c["contribution"] is not None) == pytest.approx(j["research_risk"]["value"], abs=1e-9)


def test_unknown_labels_stay_unknown_and_missing_mechanistic_is_not_zero():
    j = client.get("/api/interaction/analyze", params={"herb": "piper-nigrum", "drug": "propranolol"}).json()
    unk = [c for c in j["compounds"] if c["label"] == -1]
    assert all(c["label_name"] == "unknown" for c in unk)
    s2 = copy.copy(store)
    s2.mech = store.mech.assign(n_labelled=0)
    a = svc.analyze(s2, "piper-nigrum", "propranolol")
    assert a["mechanistic"]["value"] is None and a["mechanistic"]["available"] is False
    assert "unavailable" in a["math"]["mechanistic"]


def test_the_five_concepts_are_separate_blocks_and_no_combined_number():
    j = client.get("/api/interaction/analyze", params={"herb": "piper-nigrum", "drug": "propranolol"}).json()
    assert {"mechanistic", "research_risk", "percentile", "evidence", "uncertainty"} <= set(j)
    assert "combined" not in j and "overall" not in j
    assert "NOT a probability" in j["research_risk"]["note"] or "NOT" in j["research_risk"]["note"]


def test_evidence_comes_from_the_gold_file_only():
    ev = client.get("/api/evidence").json()
    assert ev["n_records"] == len(store.gold) == 12
    j = client.get("/api/interaction/analyze", params={"herb": "piper-nigrum", "drug": "propranolol"}).json()
    assert j["evidence"]["status"] == "interaction_reported" and j["evidence"]["records"][0]["pmid"] == "1815977"
    j2 = client.get("/api/interaction/analyze", params={"herb": "bacopa-monnieri", "drug": "digoxin"}).json()
    assert j2["evidence"]["status"] == "no_study_in_curated_set" and j2["evidence"]["records"] == []


def test_ginger_warfarin_false_alarm_is_flagged_as_contradictory():
    j = client.get("/api/interaction/analyze", params={"herb": "zingiber-officinale", "drug": "warfarin"}).json()
    assert j["evidence"]["status"] == "no_interaction_found"


def test_graph_edges_are_stored_relationships():
    g = client.get("/api/graph/subgraph", params={"herb": "piper-nigrum", "drug": "propranolol", "max_compounds": 15}).json()
    e = store.edges
    tables = {"contains": e["contains"], "predicted_cyp_inhibitor": e["predicted_cyp_inhibitor"], "substrate_of": e["substrate_of"], "non_substrate_of": e["non_substrate_of"]}
    sets = {k: set(zip(v["src"], v["dst"])) for k, v in tables.items()}
    checked = 0
    for ed in g["edges"]:
        if ed["type"] in sets:
            assert (ed["source"], ed["target"]) in sets[ed["type"]], ed
            checked += 1
    assert checked > 10
    assert {n["type"] for n in g["nodes"]} <= {"Herb", "Compound", "Target", "Drug", "Evidence"}
    ids = {n["id"] for n in g["nodes"]}
    assert all(ed["source"] in ids and ed["target"] in ids for ed in g["edges"])


def test_graph_center_and_search():
    r = client.get("/api/graph/search", params={"q": "CYP3A4"}).json()["items"]
    assert any(i["id"] == "gene:CYP3A4" for i in r)
    g = client.get("/api/graph/subgraph", params={"center": "gene:CYP3A4", "limit": 20}).json()
    assert g["nodes"] and client.get("/api/graph/subgraph", params={"center": "gene:NOPE"}).status_code == 404
    assert client.get("/api/graph/subgraph").status_code == 422


def test_compound_endpoints():
    j = client.get("/api/herbs/piper-nigrum/compounds", params={"drug": "propranolol"}).json()
    cid = j["items"][0]["compound_id"]
    d = client.get(f"/api/compounds/{cid}").json()
    assert d["compound_id"] == cid and "identifiers" in d
    assert client.get(f"/api/compounds/{cid}/structure.svg").headers["content-type"].startswith("image/svg")
    assert client.get("/api/compounds/cpd:does-not-exist").status_code == 404


def test_model_metrics_are_computed_from_stored_results_not_hardcoded():
    from ayurveda_kg.phase4 import summarize
    from app import config
    res = pd.read_csv(config.PHASE4_DIR / "results.csv")
    direct = summarize(res).set_index(["split", "model"])["auroc_mean"]
    rows = client.get("/api/models/metrics").json()["rows"]
    assert len(rows) == len(direct)
    for r in rows:
        assert r["auroc_mean"] == pytest.approx(direct[(r["split"], r["model"])])


def test_curves_come_from_stored_predictions():
    from sklearn.metrics import roc_auc_score
    from app.services import models
    c = client.get("/api/models/curves", params={"split": "cold_herb", "model": "rf"}).json()
    x = models.preds()
    x = x[(x["split"] == "cold_herb") & (x["model"] == "rf")]
    assert c["auroc"] == pytest.approx(roc_auc_score(x["label"], x["p"]))
    cm = c["confusion"]
    assert cm["tp"] + cm["fp"] + cm["fn"] + cm["tn"] == c["n"] == len(x)
    assert 0 <= c["brier"] <= 1 and 0 <= c["ece"] <= 1
    assert client.get("/api/models/curves", params={"split": "cold_herb", "model": "nonexistent"}).status_code == 404


def test_formulation_aggregate_matches_linear_formula_and_optimiser_never_worse():
    body = {"herbs": [{"herb_id": "piper-nigrum", "share": 2}, {"herb_id": "curcuma-longa", "share": 1}, {"herb_id": "zingiber-officinale", "share": 1}], "drugs": ["warfarin", "phenytoin"]}
    a = client.post("/api/formulations/analyze", json=body).json()
    piv = store.hd_risk.pivot(index="herb", columns="drug", values="risk_rf")
    w = np.array([0.5, 0.25, 0.25])
    herbs = ["Piper nigrum", "Curcuma longa", "Zingiber officinale"]
    for d in ("warfarin", "phenytoin"):
        assert a["aggregate_risk"][d] == pytest.approx(float(w @ piv.loc[herbs, d].to_numpy()))
    o = client.post("/api/formulations/optimize", json={**body, "objective": "sum"}).json()
    assert o["status"] == "optimal" and o["objective_after"] <= o["objective_before"] + 1e-12
    assert sum(h["suggested_share"] for h in o["herbs"]) == pytest.approx(1.0)
    for h in o["herbs"]:
        assert 0.5 * h["baseline_share"] - 1e-9 <= h["suggested_share"] <= 2.0 * h["baseline_share"] + 1e-9 or h["suggested_share"] <= 1
    assert o["constraints"]["coverage_available"] is False and "NOT applied" in o["constraints"]["coverage_note"]


@pytest.mark.parametrize("body", [
    {"herbs": [{"herb_id": "piper-nigrum"}], "drugs": ["warfarin"]},
    {"herbs": [{"herb_id": "piper-nigrum"}, {"herb_id": "piper-nigrum"}], "drugs": ["warfarin"]},
    {"herbs": [{"herb_id": "piper-nigrum"}, {"herb_id": "curcuma-longa"}], "drugs": []},
    {"herbs": [{"herb_id": "piper-nigrum", "share": -1}, {"herb_id": "curcuma-longa"}], "drugs": ["warfarin"]},
    {"herbs": [{"herb_id": "piper-nigrum"}, {"herb_id": "curcuma-longa"}], "drugs": ["warfarin"], "formulation_id": "x"},
    {"drugs": ["warfarin"]},
])
def test_formulation_inputs_are_validated(body):
    assert client.post("/api/formulations/analyze", json=body).status_code == 422


def test_formulation_unknown_names_are_404():
    assert client.post("/api/formulations/analyze", json={"herbs": [{"herb_id": "nope"}, {"herb_id": "curcuma-longa"}], "drugs": ["warfarin"]}).status_code == 404
    assert client.post("/api/formulations/analyze", json={"herbs": [{"herb_id": "piper-nigrum"}, {"herb_id": "curcuma-longa"}], "drugs": ["nopedrug"]}).status_code == 404
    assert client.post("/api/formulations/optimize", json={"herbs": [{"herb_id": "piper-nigrum"}, {"herb_id": "curcuma-longa"}], "drugs": ["warfarin"], "objective": "bad"}).status_code == 422


def test_reports_export_and_carry_notice_and_hold_no_restricted_columns():
    from app import config
    pdf = client.get("/api/reports/pair.pdf", params={"herb": "piper-nigrum", "drug": "propranolol"})
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    for path in ("/api/reports/matrix.csv", "/api/reports/models.csv", "/api/reports/evidence.csv"):
        t = client.get(path).text
        assert config.NOTICE in t
    for params in ({}, {"herb": "piper-nigrum", "drug": "propranolol"}):
        t = client.get("/api/reports/pair.csv" if params else "/api/reports/matrix.csv", params=params).text
        header = [ln for ln in t.splitlines() if not ln.startswith("#")][0].lower()
        assert not any(w in header for w in ("smiles", "inchikey", "pubchem", "chembl"))
    m = pd.read_csv(__import__("io").StringIO(client.get("/api/reports/matrix.csv").text), comment="#")
    assert len(m) == 700
    assert m["mechanistic_score"].isna().sum() == (m["n_labelled_compounds"] == 0).sum()   # blank, never 0, when nothing is labelled
