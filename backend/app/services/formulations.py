"""Formulation analysis and re-weighting. Calls the engine's own optimiser (ayurveda_kg.compose.optimise) and problem builder.

IMPORTANT: IMPPAT formulation records are not available on this computer (see docs/BLOCKERS.md B-001), so formulations here are
USER-COMPOSED mixtures of the scoped herbs. Shares are a risk proxy, not a dosage; the coverage floor needs therapeutic-use data and is
reported as unavailable when that data is missing."""
from __future__ import annotations

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, field_validator, model_validator

from app import config
from app.errors import ApiError
from app.services import interaction as svc
from app.services.store import DataStore

CAVEAT = ("Hypothesis-generating risk proxy, not a dosing recommendation and not evidence that a re-weighted formulation is safe. "
          "The aggregate is a linear average of herb research risks, so it cannot capture interactions between herbs, dose or abundance.")


class HerbShare(BaseModel):
    herb_id: str
    share: float = Field(1.0, gt=0, description="relative share; normalised to sum to 1")


class AnalyzeRequest(BaseModel):
    formulation_id: str | None = None
    herbs: list[HerbShare] | None = None
    drugs: list[str] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def _one_source(self):
        if bool(self.formulation_id) == bool(self.herbs):
            raise ValueError("give exactly one of 'formulation_id' or 'herbs'")
        if self.herbs and len(self.herbs) < 2:
            raise ValueError("a formulation needs at least two herbs")
        if self.herbs and len({h.herb_id for h in self.herbs}) != len(self.herbs):
            raise ValueError("each herb can appear only once")
        return self


class OptimizeRequest(AnalyzeRequest):
    coverage_floor: float = Field(0.8, ge=0.0, le=1.0)
    lower_fraction: float = Field(0.5, ge=0.0, le=1.0, description="no herb below this fraction of its baseline share")
    upper_multiple: float = Field(2.0, ge=1.0, le=10.0)
    objective: str = Field("sum", pattern="^(sum|max)$")


def list_formulations(store: DataStore) -> dict:
    items = []
    if store.forms is not None:
        f = store.forms.copy()
        f["n_in_scope"] = f["in_scope"].map(lambda x: len(set(x)))
        items = [{"id": r.id, "name": r.name, "kind": r.kind, "n_ingredients": int(r.n_ingredients), "n_in_scope": int(r.n_in_scope), "optimisable": bool(r.n_in_scope >= 2)}
                 for r in f[f["n_in_scope"] >= 1].sort_values("name").itertuples()]
    return {"items": items, "source": "IMPPAT formulations" if items else "none",
            "custom_allowed": True,
            "message": None if items else "No IMPPAT formulation records are available on this computer. Compose a mixture of scoped herbs instead (equal parts by default)."}


def _resolve(store: DataStore, req: AnalyzeRequest):
    svc.require_core(store)
    drugs = [svc.drug_name(store, d) for d in req.drugs]
    if len(set(drugs)) != len(drugs):
        raise ApiError(422, "validation_error", "Each drug can be chosen only once.")
    if req.herbs:
        names = [svc.herb_name(store, h.herb_id) for h in req.herbs]
        raw = np.array([h.share for h in req.herbs], float)
        return "custom", "User-composed formulation", names, raw / raw.sum(), 1.0, drugs
    if store.forms is None or req.formulation_id not in set(store.forms["id"]):
        raise ApiError(404, "not_found", f"Unknown formulation: {req.formulation_id}")
    f = store.forms[store.forms["id"] == req.formulation_id].iloc[0]
    from ayurveda_kg.phase5 import build_problem
    p = build_problem(list(f["in_scope"]), int(f["n_ingredients"]), store.hd_risk, drugs, store.uses, "risk_rf")
    return f["id"], f["name"], p["herbs"], p["w0"], float(p["w0"].sum()), drugs


def _risk_matrix(store, herbs, drugs):
    piv = store.hd_risk.pivot(index="herb", columns="drug", values="risk_rf")
    r = piv.reindex(index=herbs, columns=drugs)
    if r.isna().any().any():
        raise ApiError(422, "validation_error", "No research risk is stored for one of the herb-drug combinations.")
    return r.to_numpy(float)


def analyze(store: DataStore, req: AnalyzeRequest) -> dict:
    fid, name, herbs, w, total, drugs = _resolve(store, req)
    r = _risk_matrix(store, herbs, drugs)
    agg = (w @ r)
    return {"formulation_id": fid, "name": name, "drugs": drugs,
            "herbs": [{"herb": h, "share": float(s), "risk_per_drug": {d: float(r[i, j]) for j, d in enumerate(drugs)}} for i, (h, s) in enumerate(zip(herbs, w))],
            "aggregate_risk": {d: float(agg[j]) for j, d in enumerate(drugs)}, "fixed_share": float(1 - total),
            "formula": "risk(F, D) = Σ w_h × risk(h, D)", "caveat": CAVEAT, "notice": config.NOTICE}


def optimize(store: DataStore, req: OptimizeRequest) -> dict:
    from ayurveda_kg.compose import optimise
    fid, name, herbs, w, total, drugs = _resolve(store, req)
    r = _risk_matrix(store, herbs, drugs)
    A, uses = None, []
    if fid != "custom":
        from ayurveda_kg.phase5 import build_problem
        f = store.forms[store.forms["id"] == fid].iloc[0]
        p = build_problem(list(f["in_scope"]), int(f["n_ingredients"]), store.hd_risk, drugs, store.uses, "risk_rf")
        A, uses = (p["A"] if len(p["uses"]) else None), p["uses"]
    res = optimise(r, w, A=A, tau=req.coverage_floor, lo_frac=req.lower_fraction, hi_mult=req.upper_multiple, objective=req.objective)
    cov_ok = A is not None
    return {"formulation_id": fid, "name": name, "drugs": drugs, "status": res["status"], "objective": req.objective,
            "objective_label": "weighted total risk across the chosen drugs" if req.objective == "sum" else "risk of the worst single drug",
            "constraints": {"coverage_floor": req.coverage_floor if cov_ok else None, "coverage_available": cov_ok,
                            "coverage_note": None if cov_ok else "Therapeutic-use data is not available, so the coverage floor was NOT applied.",
                            "lower_fraction": req.lower_fraction, "upper_multiple": req.upper_multiple, "n_uses": len(uses)},
            "herbs": [{"herb": h, "baseline_share": float(res["w0"][i]), "suggested_share": float(res["w"][i]),
                       "change": float(res["w"][i] / res["w0"][i] - 1), "risk_per_drug": {d: float(r[i, j]) for j, d in enumerate(drugs)}} for i, h in enumerate(herbs)],
            "risk_before": {d: float(x) for d, x in zip(drugs, res["baseline_per_drug_risk"])},
            "risk_after": {d: float(x) for d, x in zip(drugs, res["per_drug_risk"])},
            "objective_before": float(res["baseline_objective"]), "objective_after": float(res["objective"]),
            "min_coverage_ratio": None if not cov_ok or np.isnan(res["min_coverage_ratio"]) else float(res["min_coverage_ratio"]),
            "flags": [f.replace(f"herb {i} ", f"{herbs[i]} ") for f in res["flags"] for i in range(len(herbs)) if f.startswith(f"herb {i} ")],
            "caveat": CAVEAT, "notice": config.NOTICE}
