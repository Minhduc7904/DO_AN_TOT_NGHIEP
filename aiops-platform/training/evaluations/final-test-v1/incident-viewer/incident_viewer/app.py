"""Các địa chỉ API (chỉ `GET`) và trang web tĩnh. Bảng địa chỉ: README.md."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .errors import ViewerError
from .models import AnalysisRow, ErrorBody, Graph, Health, IncidentDetail, IncidentRow, Timeline
from .store import Store, quality_reasons

API = "/api/v1"
STATIC = Path(__file__).parent / "static"
INCIDENT = API + "/incidents/{run_id}/{analysis_id}/{incident_id}"
HTTP_CODES = {404: "not_found", 405: "method_not_allowed"}
HEADERS = {
    # Trang chỉ dùng file của chính nó: chữ lạ trong log không thể kéo script hay ảnh từ ngoài vào.
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; "
    "frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"code": code, "message": message}, status_code=status)


def create_app(store: Store, static: Path = STATIC) -> FastAPI:
    # Tắt /docs và /redoc: hai trang này tải giao diện từ CDN, hỏng khi mất mạng.
    app = FastAPI(title="Incident viewer", version="0.1.0", docs_url=None, redoc_url=None)
    # Chỉ nhận tên máy cục bộ: chặn trang web lạ trỏ tên miền của nó về 127.0.0.1 để đọc API.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    errors: dict[int | str, dict[str, Any]] = {code: {"model": ErrorBody} for code in (404, 500)}

    @app.middleware("http")
    async def headers(request: Request, call_next: Any) -> Response:
        response = await call_next(request)
        response.headers.update(HEADERS)
        # Trang và API đọc lại mỗi lần; file trong /assets có mã băm trong tên nên giữ lâu được.
        if not request.url.path.startswith("/assets/"):
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.exception_handler(ViewerError)
    async def viewer_error(_: Request, error: ViewerError) -> JSONResponse:
        return _error(error.status, error.code, error.message)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, error: HTTPException) -> JSONResponse:
        code = HTTP_CODES.get(error.status_code, "http_error")
        return _error(error.status_code, code, str(error.detail))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        return _error(422, "invalid_request", str(error))

    @app.exception_handler(Exception)
    async def unexpected(_: Request, __: Exception) -> JSONResponse:
        # Starlette ném lại lỗi gốc sau khi trả lời, nên uvicorn vẫn ghi đủ vào log.
        return _error(500, "internal_error", "Lỗi chưa lường trước, xem log của máy chủ")

    @app.get(API + "/system/health", response_model=Health)
    def health() -> dict[str, Any]:
        found = store.scan()
        return {
            "status": "degraded" if found.skipped else "ok",
            "analyses": len(found.analyses),
            "incidents": sum(len(analysis.summaries) for analysis in found.analyses),
            "skipped": found.skipped,
            "not_completed": found.not_completed,
        }

    @app.get(API + "/analyses", response_model=list[AnalysisRow])
    def analyses() -> list[dict[str, Any]]:
        return [
            {
                "run_id": analysis.run_id,
                "analysis_id": analysis.analysis_id,
                "finished_at": analysis.finished_at,
                "quality_status": analysis.quality_status,
                "quality_reasons": quality_reasons(analysis),
                "unavailable_modalities": analysis.unavailable_modalities,
                "incident_ids": list(analysis.summaries),
            }
            for analysis in store.scan().analyses
        ]

    @app.get(API + "/incidents", response_model=list[IncidentRow])
    def incidents(run_id: str | None = None, service: str | None = None) -> list[dict[str, Any]]:
        return store.list_incidents(run_id=run_id, service=service)

    @app.get(INCIDENT, response_model=IncidentDetail, responses=errors)
    def incident(run_id: str, analysis_id: str, incident_id: str) -> dict[str, Any]:
        return store.detail(run_id, analysis_id, incident_id)

    @app.get(INCIDENT + "/result", responses=errors)
    def result(run_id: str, analysis_id: str, incident_id: str) -> Response:
        """Nguyên văn file `RcaIncidentResult`, không đi qua bước đọc rồi ghi lại JSON."""
        analysis = store.find(run_id, analysis_id, incident_id)
        return Response(store.result(analysis, incident_id).raw, media_type="application/json")

    @app.get(INCIDENT + "/evidence", responses=errors)
    def evidence(
        run_id: str, analysis_id: str, incident_id: str, service: str | None = None
    ) -> list[dict[str, Any]]:
        return store.evidence(run_id, analysis_id, incident_id, service=service)

    @app.get(INCIDENT + "/graph", response_model=Graph, responses=errors)
    def graph(run_id: str, analysis_id: str, incident_id: str) -> dict[str, Any]:
        return store.graph(run_id, analysis_id, incident_id)

    @app.get(INCIDENT + "/timeline", response_model=Timeline, responses=errors)
    def timeline(run_id: str, analysis_id: str, incident_id: str) -> dict[str, Any]:
        return store.timeline(run_id, analysis_id, incident_id)

    if (static / "index.html").is_file():
        app.mount("/", StaticFiles(directory=static, html=True))
    return app
