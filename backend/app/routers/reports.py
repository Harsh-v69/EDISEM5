from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.services import reports as r
from app.services.store import get_store

router = APIRouter(tags=["reports"])


def _csv(text: str, name: str) -> Response:
    return Response(text, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/reports/matrix.csv")
def matrix():
    return _csv(r.matrix_csv(get_store()), "herb_drug_scores.csv")


@router.get("/reports/pair.csv")
def pair_csv(herb: str = Query(...), drug: str = Query(...)):
    return _csv(r.pair_csv(get_store(), herb, drug), f"{herb}--{drug}.csv")


@router.get("/reports/pair.pdf")
def pair_pdf(herb: str = Query(...), drug: str = Query(...)):
    return Response(r.pair_pdf(get_store(), herb, drug), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{herb}--{drug}.pdf"'})


@router.get("/reports/models.csv")
def models_csv():
    return _csv(r.metrics_csv(get_store()), "model_metrics.csv")


@router.get("/reports/evidence.csv")
def evidence_csv():
    return _csv(r.evidence_csv(get_store()), "gold_evidence.csv")
