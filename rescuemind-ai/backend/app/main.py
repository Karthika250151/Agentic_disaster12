"""FastAPI application factory."""
from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.routes import router
from .core.config import Settings, get_settings
from .domain.detection import UltralyticsDetector
from .services.store import DEMO_EVENT, make_store

log = logging.getLogger("rescuemind")  # logs ids and status only; never SOS content or contacts


def create_app(settings: Settings | None = None, store=None, detector_factory=None) -> FastAPI:
    s = settings or get_settings()
    app = FastAPI(title="RescueMind AI", version="1.0.0", docs_url="/docs" if s.auth_mode == "dev" else None)
    app.state.store = store or make_store(s)
    app.state.detector_factory = detector_factory or (lambda cfg: UltralyticsDetector(cfg.yolo_weights))
    if s.seed_demo and not app.state.store.get("events", DEMO_EVENT["id"]):
        app.state.store.put("events", DEMO_EVENT)
    app.add_middleware(CORSMiddleware, allow_origins=list(s.cors_origins), allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def timing(request: Request, call_next):
        t0 = time.perf_counter()
        resp = await call_next(request)
        ms = (time.perf_counter() - t0) * 1000
        resp.headers["X-Process-Time-ms"] = f"{ms:.1f}"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        log.info("%s %s %s %.0fms", request.method, request.url.path, resp.status_code, ms)
        return resp

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception):
        log.exception("unhandled error")
        return JSONResponse({"error": {"code": "internal_error", "message": "Unexpected server error"}}, status_code=500)

    @app.get("/health")
    async def health():
        return {"status": "ok", "integrations": {
            "auth": s.auth_mode, "store": s.store_backend, "gemini": "configured" if s.gemini_api_key else "not_configured (template narration)",
            "earth_engine": "configured" if s.gee_project else "not_configured (sample data)", "yolo_weights": s.yolo_weights}}

    app.include_router(router)
    return app


app = create_app()
