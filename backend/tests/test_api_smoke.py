"""API tests that need no built data: they pin the honest 'unavailable' behaviour and input validation."""
from fastapi.testclient import TestClient

from app.main import app
from app.services.store import get_store

client = TestClient(app)
needs_data = get_store().core_ready


def test_health_binds_local_and_lists_artefacts():
    r = client.get("/api/health")
    assert r.status_code == 200
    j = r.json()
    assert j["bind"].startswith("127.0.0.1")
    assert set(j["artefacts"]) >= {"kg", "labels", "risk", "phase4", "gold"}


def test_herbs_and_drugs_come_from_the_project_scope():
    assert len(client.get("/api/herbs").json()["items"]) == 20
    assert len(client.get("/api/drugs").json()["items"]) == 35


def test_overview_never_invents_counts_when_data_is_missing():
    j = client.get("/api/overview").json()
    assert j["counts"]["herbs"] == 20 and j["counts"]["drugs"] == 35
    if not needs_data:
        assert j["counts"]["compounds"] is None and j["counts"]["labelled_pairs"] is None
        assert j["core_data_ready"] is False


def test_unknown_herb_is_404_with_consistent_error_shape():
    r = client.get("/api/interaction/analyze", params={"herb": "nope", "drug": "warfarin"})
    assert r.status_code in (404, 503)
    assert "error" in r.json() and {"code", "message"} <= set(r.json()["error"])


def test_missing_parameters_are_validation_errors():
    r = client.get("/api/interaction/analyze")
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_analysis_is_unavailable_not_fabricated_without_data():
    if needs_data:
        return
    r = client.get("/api/interaction/analyze", params={"herb": "piper-nigrum", "drug": "warfarin"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "data_unavailable"
