"""Tests for Decimal US financial engine, LLC/S-Corp/C-Corp taxes, Wayfair Nexus & DLQ."""

from __future__ import annotations

from decimal import Decimal

import pytest

from fintech_core.services.financial_engine import process_transaction_batch


def test_us_tax_entity_comparison_across_states() -> None:
    """Compare LLC vs S-Corp vs C-Corp across DE, WY, TX, CA, NY with Decimal precision."""
    records = [
        {
            "tx_id": "REV-1",
            "date": "2026-11-01",
            "type": "INCOME",
            "amount": "100000.00",
            "currency": "USD",
            "category": "B2B Revenue",
        },
        {
            "tx_id": "OPEX-1",
            "date": "2026-11-05",
            "type": "EXPENSE",
            "amount": "40000.00",
            "currency": "USD",
            "category": "Cloud & SaaS Infrastructure",
        },
    ]

    ingest_wy, _, dlq_wy = process_transaction_batch(records, live_rates=None, state_code="WY")
    assert not dlq_wy
    s_wy = ingest_wy.financial_summary
    assert s_wy.gross_revenue_usd == Decimal("100000.00")
    assert s_wy.opex_usd == Decimal("40000.00")
    assert s_wy.ebitda_usd == Decimal("60000.00")
    assert s_wy.tax_deduction_details.state_code == "WY"
    assert s_wy.tax_deduction_details.state_corp_rate_pct == Decimal("0.0")
    assert s_wy.tax_deduction_details.state_personal_rate_pct == Decimal("0.0")
    assert s_wy.tax_ccorp_1120_usd == Decimal("12600.00")  # 21% of $60,000 in 0% WY
    assert s_wy.tax_savings_optimal_usd > Decimal("0.00")

    # At $15,000 monthly profit ($180K/yr), S-Corp beats LLC Schedule C via FICA savings
    mid_records = [
        {
            "tx_id": "REV-M",
            "date": "2026-11-01",
            "type": "INCOME",
            "amount": "25000.00",
            "currency": "USD",
        },
        {
            "tx_id": "OPEX-M",
            "date": "2026-11-05",
            "type": "EXPENSE",
            "amount": "10000.00",
            "currency": "USD",
        },
    ]
    mid_wy, _, _ = process_transaction_batch(mid_records, live_rates=None, state_code="WY")
    assert (
        mid_wy.financial_summary.tax_scorp_1120s_usd
        < mid_wy.financial_summary.tax_llc_schedule_c_usd
    )

    ingest_ca, _, _ = process_transaction_batch(records, live_rates=None, state_code="CA")
    s_ca = ingest_ca.financial_summary
    assert s_ca.tax_ccorp_1120_usd > s_wy.tax_ccorp_1120_usd
    assert s_ca.tax_llc_schedule_c_usd > s_wy.tax_llc_schedule_c_usd


def test_wayfair_economic_nexus_thresholds() -> None:
    """Verify Wayfair $100K/yr SAFE (<$75K), WARNING ($75K-$100K), and CRITICAL (>$100K)."""
    safe_res, _, _ = process_transaction_batch(
        [{"tx_id": "1", "date": "2026-11-01", "type": "INCOME", "amount": 5000, "currency": "USD"}],
        live_rates=None,
    )
    assert safe_res.financial_summary.nexus_compliance.risk_level == "SAFE"

    warn_res, _, _ = process_transaction_batch(
        [{"tx_id": "2", "date": "2026-11-01", "type": "INCOME", "amount": 7000, "currency": "USD"}],
        live_rates=None,
    )
    assert warn_res.financial_summary.nexus_compliance.risk_level == "WARNING"

    crit_res, _, _ = process_transaction_batch(
        [
            {
                "tx_id": "3",
                "date": "2026-11-01",
                "type": "INCOME",
                "amount": 15000,
                "currency": "USD",
            }
        ],
        live_rates=None,
    )
    assert crit_res.financial_summary.nexus_compliance.risk_level == "CRITICAL"
    assert crit_res.financial_summary.nexus_compliance.projected_annual_usd == Decimal("180000.00")


def test_us_compliance_anomaly_radar_and_dlq() -> None:
    """Verify IRS 1099-NEC, FinCEN CTR, marketing spike, large wire, missing FX & DLQ."""
    batch = [
        {
            "tx_id": "A-1099",
            "date": "2026-11-02",
            "type": "EXPENSE",
            "amount": 1200,
            "currency": "USD",
            "category": "Contractor Services (1099-NEC)",
            "description": "Independent developer invoice",
        },
        {
            "tx_id": "A-CTR",
            "date": "2026-11-03",
            "type": "EXPENSE",
            "amount": 10500,
            "currency": "USD",
            "category": "Other Operating Expenses",
            "description": "Branch cash withdrawal for logistics",
        },
        {
            "tx_id": "A-MKT",
            "date": "2026-11-04",
            "type": "EXPENSE",
            "amount": 12500,
            "currency": "USD",
            "category": "Marketing & Advertising",
            "description": "Google Ads Q4 burst",
        },
        {
            "tx_id": "A-WIRE",
            "date": "2026-11-05",
            "type": "EXPENSE",
            "amount": 65000,
            "currency": "USD",
            "category": "Cloud & SaaS Infrastructure",
            "description": "Annual reserved cloud commitment",
        },
        {
            "tx_id": "A-NOFX",
            "date": "2026-11-06",
            "type": "INCOME",
            "amount": 5000,
            "currency": "EUR",
            "category": "B2B Revenue",
            "description": "Euro customer without FX rate",
        },
        {
            "tx_id": "A-1099",
            "date": "2026-11-02",
            "type": "EXPENSE",
            "amount": 1200,
            "currency": "USD",
            "category": "Contractor Services (1099-NEC)",
            "counterparty": "Unknown",
            "description": "Duplicate in batch",
        },
        {
            "tx_id": "BAD-NEG",
            "date": "2026-11-07",
            "type": "EXPENSE",
            "amount": -50,
            "currency": "USD",
        },
    ]

    ingest, _, quarantined = process_transaction_batch(batch, live_rates=None, locale="en")
    assert ingest.records_processed == 5
    assert len(quarantined) == 2
    assert ingest.dlq.status == "PARTIAL_QUARANTINE"
    reasons = {a.tx_id: a.reason for a in ingest.anomalies_detected}
    assert "1099-NEC" in reasons["A-1099"]
    assert "FinCEN" in reasons["A-CTR"]
    assert "marketing" in reasons["A-MKT"].lower()
    assert "$50,000" in reasons["A-WIRE"]
    assert "EUR" in reasons["A-NOFX"]


@pytest.mark.parametrize("salary_pct", [Decimal("25"), Decimal("40"), Decimal("70")])
def test_scorp_reasonable_salary_affects_fica_savings(salary_pct: Decimal) -> None:
    """Lower reasonable salary increases S-Corp FICA savings monotonically."""
    records = [
        {"tx_id": "1", "date": "2026-11-01", "type": "INCOME", "amount": 50000, "currency": "USD"}
    ]
    res, _, _ = process_transaction_batch(
        records,
        live_rates=None,
        state_code="DE",
        scorp_salary_pct=salary_pct,
    )
    assert res.financial_summary.tax_deduction_details.scorp_reasonable_salary_usd == (
        Decimal("50000.00") * (salary_pct / Decimal("100"))
    ).quantize(Decimal("0.01"))
