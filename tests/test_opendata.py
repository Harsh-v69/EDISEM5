"""Open-data fallback adapter: pure-function checks plus guards for the mistakes this adapter could make."""
import json

import numpy as np
import pandas as pd

from ayurveda_kg import build, opendata


def test_binomials_keep_scientific_names_and_drop_vernacular():
    h = {"imppat_name": "Tinospora sinensis", "aliases": ["Tinospora cordifolia", "Guduchi", "Giloy"]}
    assert opendata.binomials(h) == ["Tinospora sinensis", "Tinospora cordifolia"]


def test_wikidata_query_lists_every_name_and_asks_for_inchikey():
    q = opendata.wikidata_query(["Curcuma longa", "Curcuma domestica"])
    assert '"Curcuma longa"' in q and '"Curcuma domestica"' in q and "P235" in q and "P703" in q


def test_parse_wikidata_dedupes_by_inchikey_and_never_uses_a_qid_as_a_name(tmp_path):
    def b(k, label="Q1", smi="CC", cid="1"):
        return {"c": {"value": f"http://www.wikidata.org/entity/{label}"}, "cLabel": {"value": label}, "inchikey": {"value": k}, "smiles": {"value": smi}, "cid": {"value": cid}}
    p = tmp_path / "h.json"
    p.write_text(json.dumps({"results": {"bindings": [b("AAA-1", "Q5"), b("AAA-1", "Q5"), {**b("BBB-2", "Q6"), "cLabel": {"value": "piperine"}}]}}), encoding="utf-8")
    rows = opendata.parse_wikidata(p)
    assert len(rows) == 2
    assert {r["inchikey"]: r["name"] for r in rows} == {"AAA-1": "", "BBB-2": "piperine"}


def test_canonical_key_ignores_stereo_and_rejects_bad_smiles():
    assert opendata.canonical_key("C[C@H](N)C(=O)O") == opendata.canonical_key("C[C@@H](N)C(=O)O")
    assert opendata.canonical_key("not a smiles") is None and opendata.canonical_key("") is None and opendata.canonical_key(None) is None


def test_inhibition_files_live_where_the_substrate_loader_cannot_read_them(tmp_path, monkeypatch):
    """build.load_tdc globs tdc_cyp/*.tab and keys files by name.split('_')[0]: inhibition labels there would be read as substrate labels."""
    import inspect
    src = inspect.getsource(opendata)
    assert "data/raw/tdc_cyp_inhibition/" in src and 'data/raw/tdc_cyp/{cyp}' not in src
    d = tmp_path / "tdc_cyp"
    d.mkdir()
    pd.DataFrame({"Drug_ID": ["x"], "Y": [1]}).to_csv(d / "CYP3A4_substrate_carbonmangels.tab", sep="\t", index=False)
    assert list(build.load_tdc(str(d))) == ["CYP3A4"]


def test_predict_cyp_prefers_experimental_labels_and_records_the_source():
    smiles = ["CCO", "c1ccccc1O", "CC(=O)Nc1ccc(O)cc1", "CCCCCCCC", "c1ccc2ccccc2c1", "CC(C)Cc1ccc(cc1)C(C)C(=O)O"] * 8
    rng = np.random.default_rng(0)
    veith = {c: pd.DataFrame({"Drug_ID": range(len(smiles)), "Drug": smiles, "Y": rng.integers(0, 2, len(smiles))}) for c in opendata.CYPS}
    # the compound 'CCO' is in the experimental data, so its edge (if any) must be sourced as experimental, never as a prediction
    comp = pd.DataFrame({"id": ["cpd:a", "cpd:b", "cpd:bad"], "smiles": ["CCO", "c1ccc(cc1)C(=O)O", "???"]})
    edges, report = opendata.predict_cyp(comp, veith, nbits=256, n_estimators=20)
    assert set(edges["source"]) <= {opendata.SRC_EXPERIMENTAL, opendata.SRC_PREDICTED}
    assert not (edges["src"] == "cpd:bad").any()                               # invalid structure: no prediction invented
    assert (edges[edges["src"] == "cpd:a"]["source"] == opendata.SRC_EXPERIMENTAL).all()
    assert set(report["cyp"]) == set(opendata.CYPS) and report["cv_auroc_mean"].between(0, 1).all()
