from __future__ import annotations

from fastapi import APIRouter, Query

from app.services import models as m

router = APIRouter(tags=["models"])


@router.get("/models/metrics")
def metrics():
    return m.summary()


@router.get("/models/curves")
def curves(split: str = Query(...), model: str = Query(...), threshold: float = Query(0.5, ge=0.01, le=0.99)):
    return m.curves(split, model, threshold)


@router.get("/models/errors")
def errors(split: str = Query(...), model: str = Query(...), kind: str = Query("false_positive", pattern="^(false_positive|false_negative)$"),
           n: int = Query(15, ge=1, le=100)):
    return m.errors(split, model, kind, n)


@router.get("/models/gold")
def gold():
    return m.gold_check()


@router.get("/models/grouped")
def grouped():
    return m.grouped()
