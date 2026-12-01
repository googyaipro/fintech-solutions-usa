"""Main FastAPI application entry point with lifespan, routers, and static SPA."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api.middleware import SecurityHeadersMiddleware
from api.routes import audit, auth, privacy, rates, reports, transactions
from fintech_core.config import get_settings
from fintech_core.security.pii import PIIRedactingFilter
from fintech_core.storage.database import DatabaseManager

logging.basicConfig(level=logging.INFO)
for handler in logging.getLogger().handlers:
    handler.addFilter(PIIRedactingFilter())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite schema and enforce bounded retention cleanup on startup."""
    settings = get_settings()
    db = DatabaseManager(settings.sqlite_db_path)
    await db.initialize()
    await db.prune_expired(audit_retention_days=365)
    app.state.db = db
    yield


def create_app() -> FastAPI:
    """Create configured FastAPI instance ready for ASGI serving and testing."""
    settings = get_settings()
    app = FastAPI(
        title="FinTech Solutions USA Platform API",
        version="0.1.0",
        description=(
            "Autonomous US Financial Analytics, Tax Compliance (LLC/S-Corp/C-Corp) "
            "& Gemini 4 Neon Audit API"
        ),
        lifespan=lifespan,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-FinTech-API-Key", "X-Idempotency-Key", "Accept-Language"],
    )

    @app.exception_handler(Exception)
    async def rfc7807_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger(__name__).exception("Unhandled error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "type": "about:blank",
                "title": "Internal Server Error",
                "status": 500,
                "detail": "An unexpected error occurred while processing the request.",
            },
        )

    app.include_router(auth.router)
    app.include_router(rates.router)
    app.include_router(transactions.router)
    app.include_router(audit.router)
    app.include_router(reports.router)
    app.include_router(privacy.router)

    @app.get("/health", tags=["system"])
    async def healthcheck() -> dict[str, str]:
        return {"status": "healthy", "version": "0.1.0"}

    dist_dir = settings.frontend_dist_dir
    if dist_dir.is_dir():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/fouc-theme.js", include_in_schema=False)
        async def serve_fouc_theme() -> FileResponse:
            return FileResponse(
                dist_dir / "fouc-theme.js",
                media_type="application/javascript",
            )

        @app.get("/favicon.png", include_in_schema=False)
        @app.get("/favicon.ico", include_in_schema=False)
        async def serve_favicon() -> FileResponse:
            favicon_path = dist_dir / "favicon.png"
            return FileResponse(favicon_path, media_type="image/png")

        @app.get("/", include_in_schema=False)
        async def serve_spa_index() -> FileResponse:
            return FileResponse(dist_dir / "index.html")

    return app


app = create_app()
