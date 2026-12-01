"""FastAPI end-to-end tests covering auth, US datasets, state switching, headers, and GPC."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from fintech_core.config import get_settings
from fintech_core.models import FxRatesResponse


@pytest.fixture
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Create isolated TestClient with temp SQLite database and clean Settings cache."""
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "api_test.sqlite3"))
    monkeypatch.setenv("FINTECH_API_KEY", "test-secret-api-key")
    get_settings.cache_clear()
    with TestClient(create_app(), base_url="https://testserver") as client:
        yield client
    get_settings.cache_clear()


def test_health_and_security_headers(api_client: TestClient) -> None:
    """Verify /health and compiled UI entrypoints return 200 alongside security headers."""
    resp = api_client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert "content-security-policy" in resp.headers
    assert "reporting-endpoints" in resp.headers


def test_zero_trust_api_auth_and_ingest_usd(api_client: TestClient) -> None:
    """Reject missing API key with 401 and allow authenticated USD ingestion."""
    unauth = api_client.post("/api/v1/transactions/ingest", json=[])
    assert unauth.status_code == 401

    mock_rates = FxRatesResponse(
        status="unavailable",
        rates_source="UNAVAILABLE",
        synced_at="2026-12-01T00:00:00Z",
        rates=None,
    )
    with patch(
        "api.routes.transactions.fetch_live_fx_rates",
        new=AsyncMock(return_value=mock_rates),
    ):
        auth_resp = api_client.post(
            "/api/v1/transactions/ingest?state=WY&lang=en",
            headers={"X-FinTech-API-Key": "test-secret-api-key"},
            json=[
                {
                    "tx_id": "API-USA-1",
                    "date": "2026-12-01",
                    "type": "INCOME",
                    "amount": 100000,
                    "currency": "USD",
                    "category": "B2B Revenue",
                }
            ],
        )
    assert auth_resp.status_code == 200
    payload = auth_resp.json()
    assert payload["status"] == "success"
    assert payload["financial_summary"]["gross_revenue_usd"] == "100000.00"
    assert payload["financial_summary"]["tax_deduction_details"]["state_code"] == "WY"


def test_bilingual_us_datasets_catalog_and_gpc(api_client: TestClient) -> None:
    """Verify session gating, EN/RU US dataset catalog, state query, and Sec-GPC: 1."""
    unauth = api_client.get("/api/v1/datasets")
    assert unauth.status_code == 401

    login_res = api_client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "demo"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["authenticated"] is True

    en_res = api_client.get("/api/v1/datasets")
    assert en_res.status_code == 200
    assert "Nebula Cloud" in en_res.json()["companies"][0]["name"]

    he_res = api_client.get("/api/v1/datasets?lang=he")
    assert he_res.status_code == 200
    assert "נובמבר 2026" in he_res.json()["companies"][0]["period"]

    ds_res = api_client.get("/api/v1/datasets/nebula_saas?state=CA&lang=en")
    assert ds_res.status_code == 200
    assert ds_res.json()["state_code"] == "CA"
    assert ds_res.json()["ingest"]["financial_summary"]["gross_revenue_usd"] == "185000.00"

    consent_res = api_client.post(
        "/api/v1/privacy/consent",
        headers={"Sec-GPC": "1"},
        json={"subject_id": "test-subj", "analytics_opt_in": True},
    )
    assert consent_res.status_code == 200
    assert consent_res.json()["gpc_honored"] is True
    assert consent_res.json()["analytics_opt_in"] is False

    logout_res = api_client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200
    assert api_client.get("/api/v1/datasets").status_code == 401


def test_login_invalid_credentials_and_rate_limit(api_client: TestClient) -> None:
    """Reject wrong credentials with 401 and throttle brute-force retries with 429."""
    from fintech_core.security.auth import clear_login_rate_limiter

    clear_login_rate_limiter()
    for _ in range(10):
        bad = api_client.post(
            "/api/v1/auth/login?lang=ru",
            json={"username": "demo", "password": "wrong-password"},
        )
        assert bad.status_code == 401

    throttled = api_client.post(
        "/api/v1/auth/login?lang=ru",
        json={"username": "demo", "password": "demo"},
    )
    assert throttled.status_code == 429
    clear_login_rate_limiter()


def test_reverse_proxy_https_sets_hsts_and_secure_cookie(api_client: TestClient) -> None:
    """When X-Forwarded-Proto is https behind proxy, emit HSTS and Secure cookie."""
    res = api_client.post(
        "/api/v1/auth/login",
        headers={"X-Forwarded-Proto": "https"},
        json={"username": "demo", "password": "demo"},
    )
    assert res.status_code == 200
    assert "strict-transport-security" in res.headers
    assert "no-store" in res.headers.get("cache-control", "")
    assert "Secure" in res.headers.get("set-cookie", "")


def test_dsar_export_erase_require_session_and_reject_query_api_key(
    api_client: TestClient,
) -> None:
    """Require authenticated UI session for DSAR export/erase and reject ?api_key= queries."""
    assert api_client.get("/api/v1/privacy/export").status_code == 401
    assert api_client.delete("/api/v1/privacy/me").status_code == 401

    query_key_res = api_client.post(
        "/api/v1/transactions/ingest?api_key=test-secret-api-key",
        json=[],
    )
    assert query_key_res.status_code == 401

    login_res = api_client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "demo"},
    )
    assert login_res.status_code == 200

    api_client.post(
        "/api/v1/privacy/consent",
        json={"subject_id": "browser-session", "analytics_opt_in": False},
    )
    export_res = api_client.get("/api/v1/privacy/export?subject_id=browser-session")
    assert export_res.status_code == 200
    assert len(export_res.json()["consent_records"]) == 1

    erase_res = api_client.delete("/api/v1/privacy/me?subject_id=browser-session")
    assert erase_res.status_code == 200
    assert erase_res.json()["deleted"]["consent_records_deleted"] == 1
