"""One consistent error shape for the whole API: {"error": {"code", "message", "detail"}}."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

log = logging.getLogger("edisem.api")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, detail: dict | None = None):
        self.status, self.code, self.message, self.detail = status, code, message, detail or {}


def not_found(what: str, value: str) -> ApiError:
    return ApiError(404, "not_found", f"Unknown {what}: {value}")


def unavailable(what: str, how: str) -> ApiError:
    """Required data has not been built on this computer. Never replaced by made-up values."""
    return ApiError(503, "data_unavailable", f"{what} is not available on this computer.", {"how_to_provide": how})


def _body(status, code, message, detail=None):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail or {}}})


def install(app: FastAPI):
    @app.exception_handler(ApiError)
    async def _api(_: Request, e: ApiError):
        return _body(e.status, e.code, e.message, e.detail)

    @app.exception_handler(RequestValidationError)
    async def _val(_: Request, e: RequestValidationError):
        errs = [{"field": ".".join(str(x) for x in err["loc"] if x != "body"), "problem": err["msg"]} for err in e.errors()]
        return _body(422, "validation_error", "The request is not valid.", {"errors": errs})

    @app.exception_handler(Exception)
    async def _any(request: Request, e: Exception):
        log.exception("unhandled error on %s", request.url.path)
        return _body(500, "internal_error", "Unexpected server error. See the backend log.")
