"""DataStore: loads the engine's on-disk artefacts once and reports honestly which ones exist.

Nothing here computes science. It calls the existing engine (`ayurveda_kg`) loaders and keeps the results in memory. If an artefact
is missing the store says so (`status()`), and callers return a truthful 'unavailable' state instead of inventing values.
"""
from __future__ import annotations

import logging
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from app import config

log = logging.getLogger("edisem.store")

ARTEFACTS = {
    "kg": ("Knowledge graph tables", config.KG_DIR / "nodes_Compound.parquet"),
    "labels": ("Silver labels (compound-drug)", config.LABELS_PATH),
    "risk": ("Out-of-fold risk tables", config.PHASE5_DIR / "herb_drug_risk.parquet"),
    "phase4": ("Model evaluation results", config.PHASE4_DIR / "results.csv"),
    "predictions": ("Out-of-fold predictions", config.PHASE4_DIR / "preds"),
    "formulations": ("Formulation records", config.PHASE5_DIR / "formulations.parquet"),
    "gold": ("Literature gold set", config.GOLD_PATH),
}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


@dataclass
class DataStore:
    nodes: dict = field(default_factory=dict)
    edges: dict = field(default_factory=dict)
    labels: pd.DataFrame | None = None
    cd_risk: pd.DataFrame | None = None
    hd_risk: pd.DataFrame | None = None
    gold: pd.DataFrame | None = None
    scope: dict = field(default_factory=dict)
    uses: dict = field(default_factory=dict)
    forms: pd.DataFrame | None = None
    mech: pd.DataFrame | None = None            # herb-drug mechanistic aggregation (engine: labels.herb_drug_scores)
    herb_by_slug: dict = field(default_factory=dict)
    drug_by_slug: dict = field(default_factory=dict)
    _idx: dict = field(default_factory=dict)

    # ---------- availability ----------
    def status(self) -> dict:
        out = {}
        for key, (label, path) in ARTEFACTS.items():
            present = path.exists() and (any(path.iterdir()) if path.is_dir() else path.stat().st_size > 0)
            out[key] = {"label": label, "available": bool(present), "path": str(path.relative_to(config.REPO_ROOT)).replace("\\", "/")}
        return out

    @property
    def core_ready(self) -> bool:
        return bool(self.nodes) and self.labels is not None and self.hd_risk is not None and self.cd_risk is not None

    # ---------- loading ----------
    @classmethod
    def load(cls) -> "DataStore":
        from ayurveda_kg import curated
        from ayurveda_kg.kg import load_tables
        from ayurveda_kg.scope import load_scope

        s = cls()
        s.scope = load_scope(str(config.SCOPE_PATH))
        if config.GOLD_PATH.exists():
            s.gold = curated.load_gold(str(config.GOLD_PATH))
        st = s.status()
        if st["kg"]["available"]:
            s.nodes, s.edges = load_tables(config.KG_DIR)
        if st["labels"]["available"]:
            s.labels = pd.read_parquet(config.LABELS_PATH)
        if st["risk"]["available"]:
            s.hd_risk = pd.read_parquet(config.PHASE5_DIR / "herb_drug_risk.parquet")
            s.cd_risk = pd.read_parquet(config.PHASE5_DIR / "compound_drug_risk.parquet")
        if st["formulations"]["available"]:
            s.forms = pd.read_parquet(config.PHASE5_DIR / "formulations.parquet")
            try:
                from ayurveda_kg import phase5
                s.uses = phase5.load_uses(s.scope)
            except Exception:                                   # therapeutic-use pages are optional; the coverage floor needs them
                log.exception("could not load therapeutic uses")
        for h in s.scope["herbs"]:
            s.herb_by_slug[slug(h["imppat_name"])] = h
        for d in s.scope["drugs"]:
            s.drug_by_slug[slug(d["name"])] = d
        if s.core_ready:
            s._build_indexes()
        log.info("data store loaded: %s", {k: v["available"] for k, v in st.items()})
        return s

    def _build_indexes(self):
        from ayurveda_kg.labels import herb_drug_scores
        e, n = self.edges, self.nodes
        self.mech = herb_drug_scores(self.labels, e["contains"])
        self.mech["herb"] = self.mech["herb"].str.removeprefix("herb:")
        self.mech["drug"] = self.mech["drug"].str.removeprefix("drug:")

        def src_map(name):
            df = e.get(name)
            if df is None or df.empty:
                return {}
            col = "source" if "source" in df.columns else "sources"
            return {(a, b): str(c) for a, b, c in zip(df["src"], df["dst"], df[col])}

        self._idx = {
            "inh": src_map("predicted_cyp_inhibitor"), "sub": src_map("substrate_of"), "non": src_map("non_substrate_of"),
            "cname": dict(zip(n["Compound"]["id"], n["Compound"]["name"])),
            "crow": n["Compound"].set_index("id"),
            "contains": e["contains"].groupby("src")["dst"].apply(list).to_dict(),
            "lab": self.labels.set_index(["compound", "drug"]),
            "cd": self.cd_risk.set_index(["compound", "drug"])["p"],
        }

    def idx(self, key):
        return self._idx[key]


_store: DataStore | None = None
_lock = threading.Lock()


def get_store() -> DataStore:
    global _store
    with _lock:
        if _store is None:
            _store = DataStore.load()
        return _store


def reload_store() -> DataStore:
    global _store
    with _lock:
        _store = DataStore.load()
        return _store
