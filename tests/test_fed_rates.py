"""Tests for USD FX exchange rate service (Frankfurter/ECB) and SQLite SWR cache."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from fintech_core.services.fed_rates import fetch_live_fx_rates
from fintech_core.storage.database import DatabaseManager


@pytest.mark.asyncio
async def test_fetch_live_fx_rates_inverts_quotes_and_caches_to_sqlite(tmp_path: Path) -> None:
    """Invert USD-base Frankfurter quotes into USD-per-unit and reuse SQLite SWR cache."""
    db = DatabaseManager(tmp_path / "fx_test.sqlite3")
    await db.initialize()

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "amount": 1.0,
        "base": "USD",
        "date": "2026-12-01",
        "rates": {"EUR": 0.92, "GBP": 0.79, "CAD": 1.40, "CNY": 7.25, "MXN": 20.0},
    }

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.get.return_value = mock_response

    with patch("fintech_core.services.fed_rates.httpx.AsyncClient", return_value=mock_client):
        live = await fetch_live_fx_rates(db=db, locale="en")

    assert live.status == "success"
    assert live.rates_source == "LIVE_FRANKFURTER_API"
    assert live.rates is not None
    assert live.rates["EUR"] == Decimal("1.0870")
    assert live.rates["USD"] == Decimal("1.0")
    assert live.rates["USDT"] == Decimal("1.0000")

    # Second call should serve from SQLite cache without hitting HTTP
    cached = await fetch_live_fx_rates(db=db, locale="en")
    assert cached.status == "success"
    assert cached.rates_source == "SQLITE_CACHE"
    assert cached.rates is not None
    assert cached.rates["GBP"] == live.rates["GBP"]


@pytest.mark.asyncio
async def test_fetch_live_fx_rates_zero_stub_on_outage(tmp_path: Path) -> None:
    """Return explicit unavailable status on network error with zero fabricated stubs."""
    db = DatabaseManager(tmp_path / "fx_fail.sqlite3")
    await db.initialize()

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.get.side_effect = RuntimeError("Network timeout")

    with patch("fintech_core.services.fed_rates.httpx.AsyncClient", return_value=mock_client):
        failed = await fetch_live_fx_rates(db=db, locale="en", force_refresh=True)

    assert failed.status == "unavailable"
    assert failed.rates_source == "UNAVAILABLE"
    assert failed.rates is None
    assert failed.message is not None
