from __future__ import annotations

from fastapi import APIRouter

from app.services import formulations as f
from app.services.store import get_store

router = APIRouter(tags=["formulations"])


@router.get("/formulations")
def formulations():
    return f.list_formulations(get_store())


@router.post("/formulations/analyze")
def analyze(req: f.AnalyzeRequest):
    return f.analyze(get_store(), req)


@router.post("/formulations/optimize")
def optimize(req: f.OptimizeRequest):
    return f.optimize(get_store(), req)
