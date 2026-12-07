"""Model Lab data. Everything is computed from the engine's stored evaluation files (results.csv and the out-of-fold prediction parquet
files). If those files do not exist the endpoints say so; no curve or metric is ever filled in."""
from __future__ import annotations

import threading
from functools import lru_cache

import numpy as np
import pandas as pd

from app import config
from app.errors import ApiError, unavailable

SPLIT_INFO = {
    "cold_compound": "Test compounds were never seen in training (every drug is seen).",
    "cold_herb": "Whole herbs held out; compounds shared with training herbs are dropped, not guessed.",
    "cold_drug": "Test drugs were never seen in training. Pooled AUROC here is mostly compound-side skill.",
    "random_pair": "Inflated reference only: compounds and drugs both appear in training.",
}
MODEL_INFO = {"prior": "Per-drug positive rate", "mf": "Matrix factorisation (random split only)", "rf": "Random Forest on masked-graph features",
              "mlp": "Same network as the GNN with no message passing", "gnn": "Hetero-GraphSAGE on the masked graph",
              "rf_leaky": "Leakage ablation: the RF given the unmasked label-defining CYP features"}


def _need():
    if not (config.PHASE4_DIR / "results.csv").exists():
        raise unavailable("Model evaluation results", "Run `python -m ayurveda_kg.phase4` (resumable) after the knowledge graph and labels exist.")


_LOCK = threading.Lock()   # concurrent first requests share one load instead of each reading all predictions


def _stamp() -> tuple:
    """Cache key: changes whenever evaluation writes new results, so the lab never shows stale numbers."""
    r = config.PHASE4_DIR / "results.csv"
    d = config.PHASE4_DIR / "preds"
    return (r.stat().st_mtime_ns if r.exists() else 0, len(list(d.glob("*.parquet"))) if d.exists() else 0)


@lru_cache(maxsize=2)
def _results(stamp) -> pd.DataFrame:
    return pd.read_csv(config.PHASE4_DIR / "results.csv")


@lru_cache(maxsize=2)
def _preds(stamp) -> pd.DataFrame:
    from ayurveda_kg.phase4_report import load_preds
    return load_preds(config.PHASE4_DIR / "preds")


@lru_cache(maxsize=2)
def _grouped(stamp) -> list:
    from ayurveda_kg.phase4_report import grouped_table
    g = grouped_table(_preds(stamp))
    return [{k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()} for r in g.to_dict("records")]


def results() -> pd.DataFrame:
    _need()
    return _results(_stamp())


def preds() -> pd.DataFrame:
    d = config.PHASE4_DIR / "preds"
    if not d.exists() or not any(d.glob("*.parquet")):
        raise unavailable("Out-of-fold predictions", "Run `python -m ayurveda_kg.phase4`.")
    with _LOCK:
        return _preds(_stamp())


def grouped() -> dict:
    preds()
    with _LOCK:
        rows = _grouped(_stamp())
    return {"rows": rows,
            "note": "Within-drug AUROC ranks compounds for one drug (compound-side skill); within-compound AUROC ranks drugs for one compound (drug-side skill, 0.5 = chance). "
                    "On the cold-drug split, a high pooled AUROC with a low within-compound AUROC means the model does not generalise to unseen drugs."}


def summary() -> dict:
    from ayurveda_kg.phase4 import summarize
    res = results()
    s = summarize(res)
    rows = [{"split": r.split, "model": r.model, "auroc_mean": float(r.auroc_mean), "auroc_std": None if pd.isna(r.auroc_std) else float(r.auroc_std),
             "auroc_min": float(r.auroc_min), "auroc_max": float(r.auroc_max), "auprc_mean": float(r.auprc_mean), "p_at_100_mean": float(r.p_at_100_mean),
             "n_folds": int(r.n_folds)} for r in s.itertuples()]
    m = s.set_index(["split", "model"])["auroc_mean"]
    findings = []
    for sp in ("cold_compound", "cold_herb", "cold_drug"):
        if (sp, "rf") in m.index and (sp, "gnn") in m.index:
            findings.append({"split": sp, "rf": float(m[(sp, "rf")]), "gnn": float(m[(sp, "gnn")]), "rf_minus_gnn": float(m[(sp, "rf")] - m[(sp, "gnn")])})
        if (sp, "rf") in m.index and (sp, "rf_leaky") in m.index:
            findings.append({"split": sp, "leakage_inflation": float(m[(sp, "rf_leaky")] - m[(sp, "rf")])})
    return {"rows": rows, "findings": findings, "split_info": SPLIT_INFO, "model_info": MODEL_INFO,
            "source": "data/processed/phase4/results.csv", "notice": config.NOTICE}


def _sel(split, model) -> pd.DataFrame:
    d = preds()
    x = d[(d["split"] == split) & (d["model"] == model)]
    if x.empty:
        raise ApiError(404, "not_found", f"No predictions stored for split={split}, model={model}.")
    return x


def _thin(x, y, n=150):
    if len(x) <= n:
        return [[float(a), float(b)] for a, b in zip(x, y)]
    i = np.unique(np.linspace(0, len(x) - 1, n).astype(int))
    return [[float(x[j]), float(y[j])] for j in i]


def curves(split: str, model: str, threshold: float = 0.5) -> dict:
    from sklearn.metrics import brier_score_loss, precision_recall_curve, roc_auc_score, roc_curve, average_precision_score
    x = _sel(split, model)
    y, p = x["label"].to_numpy(int), x["p"].to_numpy(float)
    if len(set(y)) < 2:
        raise ApiError(422, "validation_error", "Only one class present; curves are undefined.")
    fpr, tpr, _ = roc_curve(y, p)
    pr, rc, _ = precision_recall_curve(y, p)
    pred = (p >= threshold).astype(int)
    tp, fp = int(((pred == 1) & (y == 1)).sum()), int(((pred == 1) & (y == 0)).sum())
    fn, tn = int(((pred == 0) & (y == 1)).sum()), int(((pred == 0) & (y == 0)).sum())
    prec, rec = (tp / (tp + fp) if tp + fp else None), (tp / (tp + fn) if tp + fn else None)
    f1 = (2 * prec * rec / (prec + rec)) if prec and rec else None
    bins = np.linspace(0, 1, 11)
    ids = np.clip(np.digitize(p, bins) - 1, 0, 9)
    cal, ece = [], 0.0
    for b in range(10):
        m = ids == b
        if m.any():
            cal.append({"bin": f"{bins[b]:.1f}-{bins[b + 1]:.1f}", "mean_predicted": float(p[m].mean()), "observed_rate": float(y[m].mean()), "n": int(m.sum())})
            ece += m.mean() * abs(p[m].mean() - y[m].mean())
    conf = np.abs(p - 0.5) * 2                                   # abstain when the model is close to 0.5
    order = np.argsort(-conf)
    correct = (pred == y)[order]
    cov = np.arange(1, len(y) + 1) / len(y)
    err = 1 - np.cumsum(correct) / np.arange(1, len(y) + 1)
    return {"split": split, "model": model, "n": int(len(y)), "n_positive": int(y.sum()), "auroc": float(roc_auc_score(y, p)), "auprc": float(average_precision_score(y, p)),
            "roc": _thin(fpr, tpr), "pr": _thin(rc, pr), "threshold": threshold,
            "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn}, "precision": prec, "recall": rec, "f1": f1,
            "false_positive_rate": fp / (fp + tn) if fp + tn else None,
            "brier": float(brier_score_loss(y, p)), "ece": float(ece), "calibration": cal,
            "selective": _thin(cov, err, 60),
            "notes": ["Curves pool the out-of-fold predictions of all folds (and average seeds), so they are descriptive, not a single test set.",
                      "Calibration describes agreement with the rule-made silver label, not with real interactions.",
                      "Selective curve: predictions closest to the threshold are withheld first; error = share of retained predictions that disagree with the silver label."]}


def errors(split: str, model: str, kind: str, n: int = 15) -> dict:
    from app.services.store import get_store
    s = get_store()
    x = _sel(split, model)
    names = dict(zip(s.nodes["Compound"]["id"], s.nodes["Compound"]["name"])) if s.nodes else {}
    if kind == "false_positive":
        x = x[x["label"] == 0].sort_values("p", ascending=False)
    else:
        x = x[x["label"] == 1].sort_values("p")
    return {"split": split, "model": model, "kind": kind, "items": [{"compound": names.get(r.compound, r.compound), "drug": r.drug.removeprefix("drug:"), "p": float(r.p), "silver_label": int(r.label)} for r in x.head(n).itertuples()]}


def gold_check() -> dict:
    from app.services.store import get_store
    from ayurveda_kg import curated
    from ayurveda_kg.labels import gold_vs_silver
    from ayurveda_kg.phase4 import gold_model_scores
    s = get_store()
    if not s.core_ready or s.gold is None:
        raise unavailable("Gold comparison", "Needs the knowledge graph, labels and gold set.")
    silver = gold_vs_silver(s.gold, s.mech.assign(herb=lambda d: "herb:" + d["herb"], drug=lambda d: "drug:" + d["drug"]))
    out = []
    for model in ("rf", "gnn"):
        d = preds()
        p = d[(d["split"] == "cold_herb") & (d["model"] == model)]
        if len(p):
            out.append(gold_model_scores(p[["compound", "drug", "p"]], s.edges["contains"], silver).assign(model=model))
    if not out:
        raise unavailable("Cold-herb predictions", "Run `python -m ayurveda_kg.phase4`.")
    g = pd.concat(out, ignore_index=True)
    nn = lambda v: None if pd.isna(v) else float(v)
    return {"items": [{"herb": r.herb, "drug": r.drug, "gold_label": int(r.label), "mechanism": r.mechanism, "model": r.model, "model_score": nn(r.model_score),
                       "model_percentile": nn(r.model_percentile), "silver_score": nn(r.frac_pos), "silver_percentile": nn(r.percentile)} for r in g.itertuples()],
            "note": "12 pairs, pending expert review: a qualitative check, not a statistical test."}
