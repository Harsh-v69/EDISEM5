"""FastAPI entry point. Start (from the backend folder):  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"""
from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app import config, errors, logging_config
from app.routers import catalog, graph, health, interaction, models, formulations, reports

logging_config.setup()
log = logging.getLogger("edisem.api")

app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, description=config.APP_SUBTITLE + ". " + config.NOTICE)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["*"])
errors.install(app)


@app.middleware("http")
async def access_log(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    log.info("method=%s path=%s status=%s ms=%.1f", request.method, request.url.path, response.status_code, (time.perf_counter() - t0) * 1000)
    response.headers["X-Research-Notice"] = "research-hypothesis-only"
    return response


for r in (health, catalog, interaction, graph, models, formulations, reports):
    app.include_router(r.router, prefix="/api")
