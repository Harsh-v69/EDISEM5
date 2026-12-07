from __future__ import annotations

from fastapi import APIRouter, Query

from app.errors import ApiError
from app.services import graph as g
from app.services.store import get_store

router = APIRouter(tags=["graph"])


@router.get("/graph/subgraph")
def subgraph(herb: str | None = None, drug: str | None = None, center: str | None = None,
             max_compounds: int = Query(25, ge=1, le=200), limit: int = Query(60, ge=1, le=300)):
    s = get_store()
    if herb and drug:
        return g.pair_graph(s, herb, drug, max_compounds)
    if center:
        return g.center_graph(s, center, limit)
    raise ApiError(422, "validation_error", "Give both 'herb' and 'drug', or a 'center' node id.")


@router.get("/graph/search")
def search(q: str = Query(..., min_length=2)):
    return {"items": g.search(get_store(), q)}
