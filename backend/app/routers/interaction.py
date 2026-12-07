from __future__ import annotations

from fastapi import APIRouter, Query

from app.errors import ApiError
from app.services import interaction as svc
from app.services.store import get_store

router = APIRouter(tags=["interaction"])


@router.get("/interaction/analyze")
def analyze(herb: str = Query(..., min_length=1), drug: str = Query(..., min_length=1)):
    return svc.analyze(get_store(), herb, drug)


@router.get("/interaction/{interaction_id}/evidence")
def evidence(interaction_id: str):
    if "--" not in interaction_id:
        raise ApiError(422, "validation_error", "interaction_id must look like '<herb-id>--<drug-id>'.")
    h, d = interaction_id.split("--", 1)
    return svc.evidence_for_pair(get_store(), h, d)
