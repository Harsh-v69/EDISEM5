from __future__ import annotations

import json
import subprocess

import pandas as pd
from fastapi import APIRouter

from app import config
from app.services.provenance import provenance, source_phrase
from app.services.store import get_store

router = APIRouter(tags=["health"])


def _git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.REPO_ROOT, capture_output=True, text=True, timeout=5).stdout.strip() or None
    except Exception:
        return None


@router.get("/health")
def health():
    s = get_store()
    return {"status": "ok", "app": config.APP_NAME, "version": config.APP_VERSION, "bind": f"{config.HOST}:{config.PORT}",
            "core_data_ready": s.core_ready, "artefacts": s.status(), "commit": _git_commit(), "data_source": provenance()["source"]}


def _model_summary():
    p = config.PHASE4_DIR / "results.csv"
    if not p.exists():
        return None
    from ayurveda_kg.phase4 import summarize
    t = summarize(pd.read_csv(p))
    return [{"split": r.split, "model": r.model, "auroc_mean": float(r.auroc_mean), "auroc_std": None if pd.isna(r.auroc_std) else float(r.auroc_std),
             "auprc_mean": float(r.auprc_mean), "n_folds": int(r.n_folds)} for r in t.itertuples()]


@router.get("/overview")
def overview():
    s = get_store()
    counts = {"herbs": len(s.scope["herbs"]), "drugs": len(s.scope["drugs"]), "compounds": None, "targets": None,
              "labelled_pairs": None, "positive_pairs": None, "negative_pairs": None, "unlabelled_pairs": None, "edges": None}
    if s.nodes:
        counts["compounds"], counts["targets"] = len(s.nodes["Compound"]), len(s.nodes["Target"])
        counts["edges"] = {k: len(v) for k, v in s.edges.items()}
    if s.labels is not None:
        vc = s.labels["label"].value_counts()
        counts.update(positive_pairs=int(vc.get(1, 0)), negative_pairs=int(vc.get(0, 0)), unlabelled_pairs=int(vc.get(-1, 0)),
                      labelled_pairs=int(vc.get(1, 0) + vc.get(0, 0)))
    manifest = json.loads(config.MANIFEST_PATH.read_text(encoding="utf-8")) if config.MANIFEST_PATH.exists() else {}
    models = _model_summary()
    return {"counts": counts, "artefacts": s.status(), "core_data_ready": s.core_ready,
            "models": {"available": models is not None, "summary": models,
                       "source": "data/processed/phase4/results.csv" if models else None},
            "manifest_entries": len(manifest), "provenance": provenance(), "gold_pairs": 0 if s.gold is None else len(s.gold),
            "limitations": ["Only 20 herbs, 35 drugs and five CYP enzymes are in scope.", f"Labels depend on predicted CYP inhibition ({source_phrase(provenance()['source'])}).",
                            "The 12-pair gold set is preliminary and awaits expert review.", "Pharmacodynamic interactions, transporters and induction are not modelled."],
            "notice": config.NOTICE}
