"""USD FX exchange rates API routes enforcing strict zero-stub behavior."""

from __future__ import annotations

from fastapi import APIRouter, Header, Query, Request

from fintech_core.i18n import normalize_locale
from fintech_core.models import FxRatesResponse
from fintech_core.services.fed_rates import fetch_live_fx_rates
from fintech_core.storage.database import DatabaseManager

router = APIRouter(prefix="/api/v1/rates", tags=["rates"])


@router.get("/fx", response_model=FxRatesResponse)
async def get_fx_rates(
    request: Request,
    force: bool = Query(default=False),
    lang: str | None = Query(default=None),
    accept_language: str | None = Header(default=None),
) -> FxRatesResponse:
    """Return official USD exchange rates or explicit unavailable status."""
    locale = normalize_locale(lang or accept_language)
    db: DatabaseManager = request.app.state.db
    return await fetch_live_fx_rates(db=db, locale=locale, force_refresh=force)
