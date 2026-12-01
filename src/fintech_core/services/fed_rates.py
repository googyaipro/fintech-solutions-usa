"""USD-based FX exchange rates service (Frankfurter/ECB) with SQLite SWR cache."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

import httpx

from fintech_core.config import get_settings
from fintech_core.i18n import SupportedLocale, translate
from fintech_core.models import FxRatesResponse
from fintech_core.storage.database import DatabaseManager

logger = logging.getLogger(__name__)
FX_PRECISION = Decimal("0.0001")
_TRACKED_CURRENCIES = ("EUR", "GBP", "CAD", "CNY", "MXN")


def _invert_to_usd(raw_rate: object) -> Decimal:
    """Invert a USD-based quote (foreign units per 1 USD) into USD per 1 foreign unit."""
    quote = Decimal(str(raw_rate))
    if not quote.is_finite() or quote <= Decimal("0"):
        raise ValueError(f"Non-positive FX quote: {raw_rate}")
    return (Decimal("1") / quote).quantize(FX_PRECISION, rounding=ROUND_HALF_UP)


async def fetch_live_fx_rates(
    db: DatabaseManager | None = None,
    locale: SupportedLocale = "en",
    force_refresh: bool = False,
) -> FxRatesResponse:
    """Fetch official ECB/Frankfurter USD exchange rates with SQLite SWR cache and zero stubs."""
    settings = get_settings()
    fed_funds = Decimal(str(settings.fed_funds_rate))
    now = datetime.now(UTC)
    synced_at = now.isoformat()

    if db is not None and not force_refresh:
        cached = await db.get_fx_state()
        if (
            cached is not None
            and cached.get("status") == "success"
            and isinstance(cached.get("rates"), dict)
            and cached["rates"]
        ):
            try:
                fetched_dt = datetime.fromisoformat(str(cached["fetched_at"]))
                if fetched_dt.tzinfo is None:
                    fetched_dt = fetched_dt.replace(tzinfo=UTC)
                age_seconds = (now - fetched_dt).total_seconds()
                if age_seconds <= settings.fx_cache_ttl_seconds:
                    cached_rates = {str(k): Decimal(str(v)) for k, v in cached["rates"].items()}
                    return FxRatesResponse(
                        status="success",
                        rates_source="SQLITE_CACHE",
                        synced_at=str(cached["fetched_at"]),
                        date_fx=str(cached["date_fx"]) if cached.get("date_fx") else None,
                        rates=cached_rates,
                        fed_funds_rate=fed_funds,
                    )
            except (ValueError, TypeError, InvalidOperation):
                pass

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(settings.fx_api_url)
            response.raise_for_status()
            payload = response.json()

        raw_rates = payload.get("rates")
        if not isinstance(raw_rates, dict) or "EUR" not in raw_rates or "GBP" not in raw_rates:
            raise ValueError("Missing required EUR/GBP structures in Frankfurter FX payload")

        rates: dict[str, Decimal] = {}
        for cur in _TRACKED_CURRENCIES:
            if cur in raw_rates:
                rates[cur] = _invert_to_usd(raw_rates[cur])
        rates["USDT"] = Decimal("1.0000")
        rates["USD"] = Decimal("1.0")

        date_fx = payload.get("date")

        if db is not None:
            await db.save_fx_state(
                status="success",
                rates_payload={k: str(v) for k, v in rates.items()},
                date_fx=str(date_fx) if date_fx else None,
                fetched_at=synced_at,
            )

        return FxRatesResponse(
            status="success",
            rates_source="LIVE_FRANKFURTER_API",
            synced_at=synced_at,
            date_fx=str(date_fx) if date_fx else None,
            rates=rates,
            fed_funds_rate=fed_funds,
        )
    except Exception as exc:
        logger.warning("USD FX API fetch failed: %s", exc)
        if db is not None:
            await db.save_fx_state(
                status="unavailable",
                rates_payload=None,
                date_fx=None,
                fetched_at=synced_at,
            )
        return FxRatesResponse(
            status="unavailable",
            rates_source="UNAVAILABLE",
            synced_at=synced_at,
            rates=None,
            fed_funds_rate=fed_funds,
            message=translate("errors.services.fxUnavailable", locale=locale),
        )
