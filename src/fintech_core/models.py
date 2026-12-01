"""Strict Pydantic v2 domain models and API DTOs with Decimal USD currency safety."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

UsStateCode = Literal["DE", "WY", "TX", "CA", "NY"]


class TransactionInput(BaseModel):
    """Normalized incoming transaction record."""

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    tx_id: str | None = None
    date: str
    type: Literal["INCOME", "EXPENSE"]
    amount: Decimal
    currency: str = "USD"
    category: str = "Other"
    counterparty: str = "Unknown"
    account_num: str | None = None
    description: str = ""
    fx_rate: Decimal | None = None
    amount_usd: Decimal | None = None


class ProcessedTransaction(BaseModel):
    """Transaction normalized into USD alongside US compliance anomaly flags."""

    tx_id: str
    date: str
    type: Literal["INCOME", "EXPENSE"]
    amount: Decimal
    currency: str
    fx_rate: Decimal | None
    amount_usd: Decimal
    category: str
    counterparty: str
    description: str
    is_anomaly: bool = False
    anomaly_reason: str | None = None


class AnomalyItem(BaseModel):
    """Transaction flagged by deterministic US risk, IRS, or FinCEN rules."""

    tx_id: str
    date: str
    category: str
    amount_usd: Decimal
    reason: str


class DlqRecord(BaseModel):
    """Quarantined malformed or duplicate batch entry."""

    tx_id: str
    date: str
    amount: Any
    currency: Any
    type: Any
    category: str
    counterparty: str
    quarantine_reason: str
    quarantined_at: str


class DlqSummary(BaseModel):
    """Batch quarantine statistics."""

    status: Literal["HEALTHY", "PARTIAL_QUARANTINE", "ALL_RECORDS_QUARANTINED", "EMPTY"]
    total_incoming: int
    valid_records_count: int
    quarantined_count: int
    quarantined_records: list[DlqRecord] = Field(default_factory=list)


class UsTaxDeductionDetails(BaseModel):
    """US IRC § 199A QBI, IRC § 164(f) SE deduction, S-Corp FICA & State breakdown."""

    qbi_199a_deduction_usd: Decimal
    se_tax_half_deduction_usd: Decimal
    scorp_reasonable_salary_usd: Decimal
    scorp_fica_savings_usd: Decimal
    estimated_quarterly_tax_usd: Decimal
    state_code: UsStateCode
    state_corp_rate_pct: Decimal
    state_personal_rate_pct: Decimal
    law_references: str


class SalesTaxNexusSummary(BaseModel):
    """South Dakota v. Wayfair ($100K/yr) predictive Economic Nexus monitoring."""

    law_reference: str
    threshold_usd: Decimal
    projected_annual_usd: Decimal
    utilization_pct: Decimal
    risk_level: Literal["SAFE", "WARNING", "CRITICAL"]
    estimated_sales_tax_annual_usd: Decimal
    estimated_sales_tax_monthly_usd: Decimal
    recommendation: str


class FinancialSummary(BaseModel):
    """Deterministic US GAAP P&L, entity tax optimization, and liquidity metrics."""

    gross_revenue_usd: Decimal
    opex_usd: Decimal
    ebitda_usd: Decimal
    expense_share_pct: Decimal
    net_profit_usd: Decimal
    net_margin_pct: Decimal
    tax_llc_schedule_c_usd: Decimal
    tax_scorp_1120s_usd: Decimal
    tax_ccorp_1120_usd: Decimal
    tax_savings_optimal_usd: Decimal
    recommended_regime: str
    tax_advice: str
    runway_months: Decimal
    cash_on_hand_usd: Decimal
    tax_deduction_details: UsTaxDeductionDetails
    category_breakdown: dict[str, Decimal]
    nexus_compliance: SalesTaxNexusSummary


class FxRatesResponse(BaseModel):
    """Live USD FX response adhering to strict Zero-Stub policy."""

    status: Literal["success", "unavailable"]
    rates_source: str
    synced_at: str
    date_fx: str | None = None
    rates: dict[str, Decimal] | None = None
    fed_funds_rate: Decimal = Decimal("4.50")
    message: str | None = None


class IngestResponse(BaseModel):
    """Full transaction ingestion, USD normalization, and US summary response."""

    status: Literal["success", "quarantined", "insufficient_data"]
    idempotent_replayed: bool = False
    idempotency_key: str | None = None
    snapshot_id: str | None = None
    message: str
    records_processed: int
    applied_fx_rates: dict[str, Decimal] | None = None
    financial_summary: FinancialSummary
    anomalies_detected: list[AnomalyItem] = Field(default_factory=list)
    dlq: DlqSummary
    timestamp: str


class AiAuditRequest(BaseModel):
    """Explicit manual trigger request payload for Gemini 4 Neon US CFO audit."""

    company_name: str
    period: str
    locale: Literal["en", "ru", "he"] = "en"
    financial_summary: FinancialSummary
    anomalies: list[AnomalyItem] = Field(default_factory=list)
    applied_fx_rates: dict[str, Decimal] | None = None


class CfoAuditReport(BaseModel):
    """Structured output contract enforced on Gemini 4 Neon."""

    executive_summary: list[str]
    anomalies_review: str
    tax_strategy: str
    runway_assessment: str
    top_actions: list[str]


class AiAuditResponse(BaseModel):
    """Response returned to the frontend from the US CFO AI Auditor."""

    status: Literal["success", "unavailable", "insufficient_data"]
    model_used: str
    locale: Literal["en", "ru", "he"]
    company_name: str
    period: str
    ai_audit_report: str
    structured_audit: CfoAuditReport | None = None
    generated_at: str


class TelegramReportRequest(BaseModel):
    """Payload for Telegram visual infographic dispatch."""

    company_name: str
    period: str
    locale: Literal["en", "ru", "he"] = "en"
    financial_summary: FinancialSummary
    ai_audit_report: str = ""
