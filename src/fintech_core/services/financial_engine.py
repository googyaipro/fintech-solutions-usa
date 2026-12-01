"""Decimal-precision US financial engine, entity tax optimizer, Wayfair Nexus & DLQ."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Literal

from fintech_core.i18n import SupportedLocale, translate
from fintech_core.models import (
    AnomalyItem,
    DlqRecord,
    DlqSummary,
    FinancialSummary,
    IngestResponse,
    ProcessedTransaction,
    SalesTaxNexusSummary,
    UsStateCode,
    UsTaxDeductionDetails,
)
from fintech_core.security.pii import sanitize_ledger_text

MONEY_Q = Decimal("0.01")
PCT_Q = Decimal("0.1")
RATIO_Q = Decimal("0.01")

NEXUS_THRESHOLD_USD = Decimal("100000.00")
NEXUS_WARNING_USD = Decimal("75000.00")
BENCHMARK_SALES_TAX_RATE = Decimal("0.0725")

FEDERAL_CCORP_RATE = Decimal("0.21")
FEDERAL_PASSTHROUGH_EFFECTIVE_RATE = Decimal("0.24")
SS_MONTHLY_WAGE_CAP_USD = Decimal("14675.00")  # $176,100 annual SS wage base / 12
_MAX_MONETARY_AMOUNT = Decimal("1000000000000")

# (Corporate Tax Rate, Personal Income Tax Rate)
US_STATE_TAX_RATES: dict[UsStateCode, tuple[Decimal, Decimal]] = {
    "DE": (Decimal("0.0870"), Decimal("0.0660")),
    "WY": (Decimal("0.0000"), Decimal("0.0000")),
    "TX": (Decimal("0.0000"), Decimal("0.0000")),
    "CA": (Decimal("0.0884"), Decimal("0.0930")),
    "NY": (Decimal("0.0650"), Decimal("0.0685")),
}

LiteralRisk = Literal["SAFE", "WARNING", "CRITICAL"]


def _parse_safe_positive_decimal(raw_val: Any) -> Decimal | None:
    """Parse bounded, finite positive Decimal; return None for NaN, Infinity, or malformed input."""
    if raw_val is None or isinstance(raw_val, bool):
        return None
    try:
        dec = Decimal(str(raw_val).strip())
    except (InvalidOperation, ValueError):
        return None
    if not dec.is_finite() or dec <= Decimal("0") or dec > _MAX_MONETARY_AMOUNT:
        return None
    return dec


def _q2(value: Decimal) -> Decimal:
    return value.quantize(MONEY_Q, rounding=ROUND_HALF_UP)


def _is_valid_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    candidate = value.strip().replace("Z", "+00:00")
    try:
        datetime.fromisoformat(candidate)
        return True
    except ValueError:
        return False


def compute_batch_fingerprint(raw_records: list[Any]) -> str:
    """Compute deterministic SHA-256 idempotency fingerprint for a transaction batch."""
    serialized = json.dumps(raw_records, sort_keys=True, ensure_ascii=False, default=str)
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]
    return f"sha256_{digest}"


def build_empty_financial_summary(
    locale: SupportedLocale = "en",
    state_code: UsStateCode = "DE",
) -> FinancialSummary:
    """Return zeroed FinancialSummary when batch contains no valid records."""
    corp_rate, personal_rate = US_STATE_TAX_RATES[state_code]
    return FinancialSummary(
        gross_revenue_usd=Decimal("0.00"),
        opex_usd=Decimal("0.00"),
        ebitda_usd=Decimal("0.00"),
        expense_share_pct=Decimal("0.0"),
        net_profit_usd=Decimal("0.00"),
        net_margin_pct=Decimal("0.0"),
        tax_llc_schedule_c_usd=Decimal("0.00"),
        tax_scorp_1120s_usd=Decimal("0.00"),
        tax_ccorp_1120_usd=Decimal("0.00"),
        tax_savings_optimal_usd=Decimal("0.00"),
        recommended_regime=translate("tax.llcName", locale=locale),
        tax_advice=translate("dashboard.kpi.awaitingData", locale=locale),
        runway_months=Decimal("0.00"),
        cash_on_hand_usd=Decimal("0.00"),
        tax_deduction_details=UsTaxDeductionDetails(
            qbi_199a_deduction_usd=Decimal("0.00"),
            se_tax_half_deduction_usd=Decimal("0.00"),
            scorp_reasonable_salary_usd=Decimal("0.00"),
            scorp_fica_savings_usd=Decimal("0.00"),
            estimated_quarterly_tax_usd=Decimal("0.00"),
            state_code=state_code,
            state_corp_rate_pct=(corp_rate * Decimal("100")).quantize(
                PCT_Q, rounding=ROUND_HALF_UP
            ),
            state_personal_rate_pct=(personal_rate * Decimal("100")).quantize(
                PCT_Q, rounding=ROUND_HALF_UP
            ),
            law_references=translate("tax.ircLawsRef", locale=locale),
        ),
        category_breakdown={},
        nexus_compliance=SalesTaxNexusSummary(
            law_reference=translate("tax.wayfairRef", locale=locale),
            threshold_usd=NEXUS_THRESHOLD_USD,
            projected_annual_usd=Decimal("0.00"),
            utilization_pct=Decimal("0.0"),
            risk_level="SAFE",
            estimated_sales_tax_annual_usd=Decimal("0.00"),
            estimated_sales_tax_monthly_usd=Decimal("0.00"),
            recommendation=translate(
                "tax.nexusSafe",
                locale=locale,
                projected="0.00",
                pct="0.0",
            ),
        ),
    )


def _detect_anomaly(
    tx_id: str,
    tx_date: str,
    tx_type: str,
    currency: str,
    category: str,
    description: str,
    amt_usd: Decimal,
    rate_missing: bool,
    locale: SupportedLocale,
) -> AnomalyItem | None:
    desc_lower = description.lower()
    cat_lower = category.lower()

    if rate_missing:
        return AnomalyItem(
            tx_id=tx_id,
            date=tx_date,
            category=category,
            amount_usd=amt_usd,
            reason=translate("errors.anomaly.missingLiveFx", locale=locale, currency=currency),
        )
    if any(m in desc_lower for m in ("duplicate", "double charge", "дубль", "повторное списание")):
        return AnomalyItem(
            tx_id=tx_id,
            date=tx_date,
            category=category,
            amount_usd=amt_usd,
            reason=translate("errors.anomaly.duplicateCharge", locale=locale),
        )
    if amt_usd >= Decimal("9000") and any(
        m in desc_lower
        for m in ("cash", "atm", "currency deposit", "cash withdrawal", "structuring")
    ):
        return AnomalyItem(
            tx_id=tx_id,
            date=tx_date,
            category=category,
            amount_usd=amt_usd,
            reason=translate("errors.anomaly.fincenCtr", locale=locale),
        )
    if (
        tx_type == "EXPENSE"
        and amt_usd > Decimal("10000")
        and any(m in cat_lower for m in ("marketing", "advert", "маркетинг", "реклам"))
    ):
        return AnomalyItem(
            tx_id=tx_id,
            date=tx_date,
            category=category,
            amount_usd=amt_usd,
            reason=translate("errors.anomaly.marketingSpike", locale=locale),
        )
    if tx_type == "EXPENSE" and amt_usd > Decimal("50000"):
        return AnomalyItem(
            tx_id=tx_id,
            date=tx_date,
            category=category,
            amount_usd=amt_usd,
            reason=translate("errors.anomaly.largePayout", locale=locale),
        )
    if (
        tx_type == "EXPENSE"
        and amt_usd >= Decimal("600")
        and (
            any(m in cat_lower for m in ("1099", "contractor", "freelance", "consultant", "подряд"))
            or any(
                m in desc_lower
                for m in ("1099", "contractor", "freelance", "consultant", "individual")
            )
        )
    ):
        return AnomalyItem(
            tx_id=tx_id,
            date=tx_date,
            category=category,
            amount_usd=amt_usd,
            reason=translate("errors.anomaly.contractor1099", locale=locale),
        )
    return None


def _compute_nexus_compliance(
    total_revenue: Decimal,
    locale: SupportedLocale,
) -> SalesTaxNexusSummary:
    projected_annual = _q2(total_revenue * Decimal("12"))
    utilization = ((projected_annual / NEXUS_THRESHOLD_USD) * Decimal("100")).quantize(
        PCT_Q, rounding=ROUND_HALF_UP
    )
    sales_tax_annual = _q2(projected_annual * BENCHMARK_SALES_TAX_RATE)
    sales_tax_monthly = _q2(total_revenue * BENCHMARK_SALES_TAX_RATE)
    projected_k = f"{(projected_annual / Decimal('1000')):.1f}"

    if projected_annual > NEXUS_THRESHOLD_USD:
        risk_level: LiteralRisk = "CRITICAL"
        recommendation = translate(
            "tax.nexusCritical",
            locale=locale,
            projected=projected_k,
            pct=str(utilization),
            monthly=f"{sales_tax_monthly:,.2f}",
        )
    elif projected_annual >= NEXUS_WARNING_USD:
        risk_level = "WARNING"
        recommendation = translate(
            "tax.nexusWarning",
            locale=locale,
            projected=projected_k,
            pct=str(utilization),
        )
    else:
        risk_level = "SAFE"
        recommendation = translate(
            "tax.nexusSafe",
            locale=locale,
            projected=projected_k,
            pct=str(utilization),
        )

    return SalesTaxNexusSummary(
        law_reference=translate("tax.wayfairRef", locale=locale),
        threshold_usd=NEXUS_THRESHOLD_USD,
        projected_annual_usd=projected_annual,
        utilization_pct=utilization,
        risk_level=risk_level,
        estimated_sales_tax_annual_usd=sales_tax_annual,
        estimated_sales_tax_monthly_usd=sales_tax_monthly,
        recommendation=recommendation,
    )


def process_transaction_batch(
    raw_records: list[Any],
    live_rates: dict[str, Decimal] | None,
    locale: SupportedLocale = "en",
    idempotency_key: str | None = None,
    state_code: UsStateCode = "DE",
    scorp_salary_pct: Decimal = Decimal("40"),
) -> tuple[IngestResponse, list[ProcessedTransaction], list[DlqRecord]]:
    """Validate batch into DLQ, normalize USD FX with zero stubs, calculate US taxes & risks."""
    now_iso = datetime.now(UTC).isoformat()

    if not raw_records:
        empty_summary = build_empty_financial_summary(locale=locale, state_code=state_code)
        resp = IngestResponse(
            status="insufficient_data",
            idempotency_key=idempotency_key,
            message=translate("errors.batch.empty", locale=locale),
            records_processed=0,
            applied_fx_rates=live_rates,
            financial_summary=empty_summary,
            anomalies_detected=[],
            dlq=DlqSummary(
                status="EMPTY",
                total_incoming=0,
                valid_records_count=0,
                quarantined_count=0,
                quarantined_records=[],
            ),
            timestamp=now_iso,
        )
        return resp, [], []

    seen_hashes: set[str] = set()
    valid_txs: list[ProcessedTransaction] = []
    quarantined: list[DlqRecord] = []
    anomalies: list[AnomalyItem] = []

    for idx, raw in enumerate(raw_records):
        if not isinstance(raw, dict):
            quarantined.append(
                DlqRecord(
                    tx_id=f"DLQ-{idx + 1}",
                    date=now_iso[:10],
                    amount=sanitize_ledger_text(str(raw), max_len=64),
                    currency="N/A",
                    type="N/A",
                    category="Unknown",
                    counterparty="Unknown",
                    quarantine_reason=translate("errors.dlq.invalidObject", locale=locale),
                    quarantined_at=now_iso,
                )
            )
            continue

        dlq_reason: str | None = None
        parsed_amount = _parse_safe_positive_decimal(raw.get("amount"))
        amount_dec = parsed_amount if parsed_amount is not None else Decimal("0")
        if parsed_amount is None:
            dlq_reason = translate("errors.dlq.invalidAmount", locale=locale)

        tx_type_raw = sanitize_ledger_text(str(raw.get("type", "")), max_len=24).upper()
        currency_raw = sanitize_ledger_text(str(raw.get("currency", "")), max_len=16).upper()
        date_raw = raw.get("date")

        if dlq_reason is None and not currency_raw:
            dlq_reason = translate("errors.dlq.missingCurrency", locale=locale)
        if dlq_reason is None and tx_type_raw not in ("INCOME", "EXPENSE"):
            dlq_reason = translate("errors.dlq.invalidType", locale=locale)
        if dlq_reason is None and not _is_valid_iso_date(date_raw):
            dlq_reason = translate("errors.dlq.invalidDate", locale=locale)

        explicit_fx = raw.get("fx_rate")
        parsed_explicit_fx: Decimal | None = None
        if dlq_reason is None and explicit_fx is not None:
            parsed_explicit_fx = _parse_safe_positive_decimal(explicit_fx)
            if parsed_explicit_fx is None:
                dlq_reason = translate("errors.dlq.invalidAmount", locale=locale)

        explicit_usd = raw.get("amount_usd")
        parsed_explicit_usd: Decimal | None = None
        if dlq_reason is None and explicit_usd is not None:
            parsed_explicit_usd = _parse_safe_positive_decimal(explicit_usd)
            if parsed_explicit_usd is None:
                dlq_reason = translate("errors.dlq.invalidAmount", locale=locale)

        if dlq_reason is not None:
            quarantined.append(
                DlqRecord(
                    tx_id=sanitize_ledger_text(
                        str(raw.get("tx_id") or f"DLQ-{idx + 1}"), max_len=64
                    )
                    or f"DLQ-{idx + 1}",
                    date=sanitize_ledger_text(str(date_raw or now_iso[:10]), max_len=32),
                    amount=sanitize_ledger_text(str(raw.get("amount") or ""), max_len=64),
                    currency=sanitize_ledger_text(str(raw.get("currency") or ""), max_len=16),
                    type=sanitize_ledger_text(str(raw.get("type") or ""), max_len=24),
                    category=sanitize_ledger_text(
                        str(raw.get("category") or "Unknown"), max_len=100
                    ),
                    counterparty=sanitize_ledger_text(
                        str(raw.get("counterparty") or "Unknown"), max_len=255
                    ),
                    quarantine_reason=dlq_reason,
                    quarantined_at=now_iso,
                )
            )
            continue

        tx_type_typed: str = tx_type_raw
        tx_date_str = sanitize_ledger_text(str(date_raw), max_len=32)
        category = sanitize_ledger_text(str(raw.get("category") or "Other"), max_len=100)
        counterparty = sanitize_ledger_text(str(raw.get("counterparty") or "Unknown"), max_len=255)
        description = sanitize_ledger_text(str(raw.get("description") or ""), max_len=1000)

        dedupe_key = f"{tx_date_str}_{amount_dec}_{currency_raw}_{counterparty}_{tx_type_typed}"
        if dedupe_key in seen_hashes:
            quarantined.append(
                DlqRecord(
                    tx_id=sanitize_ledger_text(
                        str(raw.get("tx_id") or f"DUP-{idx + 1}"), max_len=64
                    )
                    or f"DUP-{idx + 1}",
                    date=tx_date_str,
                    amount=str(amount_dec),
                    currency=currency_raw,
                    type=tx_type_typed,
                    category=category,
                    counterparty=counterparty,
                    quarantine_reason=translate("errors.dlq.duplicateInBatch", locale=locale),
                    quarantined_at=now_iso,
                )
            )
            continue
        seen_hashes.add(dedupe_key)

        rate: Decimal | None = None
        rate_missing = False
        if parsed_explicit_fx is not None:
            rate = parsed_explicit_fx
        elif currency_raw == "USD":
            rate = Decimal("1.0")
        elif live_rates and currency_raw in live_rates:
            rate = live_rates[currency_raw]
        else:
            rate_missing = True

        if parsed_explicit_usd is not None:
            amt_usd = _q2(parsed_explicit_usd)
        elif rate is not None:
            amt_usd = _q2(amount_dec * rate)
        else:
            amt_usd = Decimal("0.00")

        tx_id = (
            sanitize_ledger_text(str(raw.get("tx_id") or f"TX-{idx + 1}"), max_len=64)
            or f"TX-{idx + 1}"
        )
        anomaly = _detect_anomaly(
            tx_id=tx_id,
            tx_date=tx_date_str,
            tx_type=tx_type_typed,
            currency=currency_raw,
            category=category,
            description=description,
            amt_usd=amt_usd,
            rate_missing=rate_missing,
            locale=locale,
        )
        if anomaly is not None:
            anomalies.append(anomaly)

        valid_txs.append(
            ProcessedTransaction(
                tx_id=tx_id,
                date=tx_date_str,
                type=tx_type_typed,  # type: ignore[arg-type]
                amount=amount_dec,
                currency=currency_raw,
                fx_rate=rate,
                amount_usd=amt_usd,
                category=category,
                counterparty=counterparty,
                description=description,
                is_anomaly=anomaly is not None,
                anomaly_reason=anomaly.reason if anomaly else None,
            )
        )

    if not valid_txs:
        empty_summary = build_empty_financial_summary(locale=locale, state_code=state_code)
        resp = IngestResponse(
            status="quarantined",
            idempotency_key=idempotency_key,
            message=translate("errors.batch.allQuarantined", locale=locale),
            records_processed=0,
            applied_fx_rates=live_rates,
            financial_summary=empty_summary,
            anomalies_detected=[],
            dlq=DlqSummary(
                status="ALL_RECORDS_QUARANTINED",
                total_incoming=len(quarantined),
                valid_records_count=0,
                quarantined_count=len(quarantined),
                quarantined_records=quarantined,
            ),
            timestamp=now_iso,
        )
        return resp, [], quarantined

    summary = compute_financial_summary(
        valid_txs,
        locale=locale,
        state_code=state_code,
        scorp_salary_pct=scorp_salary_pct,
    )
    snap_digest = hashlib.sha256(f"{now_iso}{len(valid_txs)}".encode()).hexdigest()[:8].upper()
    snapshot_id = f"SNAP-{snap_digest}"

    dlq_summary = DlqSummary(
        status="PARTIAL_QUARANTINE" if quarantined else "HEALTHY",
        total_incoming=len(valid_txs) + len(quarantined),
        valid_records_count=len(valid_txs),
        quarantined_count=len(quarantined),
        quarantined_records=quarantined,
    )

    resp = IngestResponse(
        status="success",
        idempotency_key=idempotency_key,
        snapshot_id=snapshot_id,
        message=translate("errors.batch.ingestSuccess", locale=locale),
        records_processed=len(valid_txs),
        applied_fx_rates=live_rates,
        financial_summary=summary,
        anomalies_detected=anomalies,
        dlq=dlq_summary,
        timestamp=now_iso,
    )
    return resp, valid_txs, quarantined


def compute_financial_summary(
    transactions: list[ProcessedTransaction],
    locale: SupportedLocale = "en",
    cash_on_hand_usd: Decimal | None = None,
    state_code: UsStateCode = "DE",
    scorp_salary_pct: Decimal = Decimal("40"),
) -> FinancialSummary:
    """Compute Decimal US GAAP P&L, LLC vs S-Corp vs C-Corp, Wayfair Nexus, and Runway."""
    total_revenue = Decimal("0.00")
    total_opex = Decimal("0.00")
    category_breakdown: dict[str, Decimal] = {}

    for tx in transactions:
        amt = _q2(tx.amount_usd)
        if tx.type == "INCOME":
            total_revenue += amt
        else:
            total_opex += amt
            category_breakdown[tx.category] = _q2(
                category_breakdown.get(tx.category, Decimal("0.00")) + amt
            )

    total_revenue = _q2(total_revenue)
    total_opex = _q2(total_opex)
    ebitda = _q2(total_revenue - total_opex)
    expense_share = (
        ((total_opex / total_revenue) * Decimal("100")).quantize(PCT_Q, rounding=ROUND_HALF_UP)
        if total_revenue > Decimal("0")
        else Decimal("0.0")
    )

    profit = max(Decimal("0.00"), ebitda)
    state_corp_rate, state_personal_rate = US_STATE_TAX_RATES[state_code]

    # 1. Single-Member LLC / Sole Prop (Schedule C + SE Tax 15.3% + IRC § 164(f) + § 199A QBI)
    se_base = _q2(profit * Decimal("0.9235"))
    ss_tax = _q2(min(se_base, SS_MONTHLY_WAGE_CAP_USD) * Decimal("0.124"))
    medicare_tax = _q2(se_base * Decimal("0.029"))
    se_tax = _q2(ss_tax + medicare_tax)
    se_half_deduction = _q2(se_tax * Decimal("0.50"))
    qbi_base_llc = max(Decimal("0.00"), _q2(profit - se_half_deduction))
    qbi_deduction_llc = _q2(qbi_base_llc * Decimal("0.20"))
    taxable_fed_llc = max(Decimal("0.00"), _q2(qbi_base_llc - qbi_deduction_llc))
    tax_llc = _q2(
        se_tax
        + taxable_fed_llc * FEDERAL_PASSTHROUGH_EFFECTIVE_RATE
        + qbi_base_llc * state_personal_rate
    )

    # 2. S-Corp (Form 1120-S: W-2 Reasonable Salary + FICA-exempt Distributions + § 199A QBI)
    salary_ratio = min(Decimal("70"), max(Decimal("25"), scorp_salary_pct)) / Decimal("100")
    scorp_salary = _q2(profit * salary_ratio)
    scorp_distributions = max(Decimal("0.00"), _q2(profit - scorp_salary))
    fica_ss = _q2(min(scorp_salary, SS_MONTHLY_WAGE_CAP_USD) * Decimal("0.124"))
    fica_med = _q2(scorp_salary * Decimal("0.029"))
    scorp_fica = _q2(fica_ss + fica_med)
    qbi_deduction_scorp = _q2(scorp_distributions * Decimal("0.20"))
    taxable_fed_scorp = max(Decimal("0.00"), _q2(profit - qbi_deduction_scorp))
    tax_scorp = _q2(
        scorp_fica
        + taxable_fed_scorp * FEDERAL_PASSTHROUGH_EFFECTIVE_RATE
        + profit * state_personal_rate
    )
    scorp_fica_savings = max(Decimal("0.00"), _q2(se_tax - scorp_fica))

    # 3. C-Corp (Form 1120: 21% Federal IRC § 11 + State Corporate Rate)
    tax_ccorp = _q2(profit * (FEDERAL_CCORP_RATE + state_corp_rate))

    # Optimal Entity Selection
    tax_map: dict[Literal["llc", "scorp", "ccorp"], Decimal] = {
        "llc": tax_llc,
        "scorp": tax_scorp,
        "ccorp": tax_ccorp,
    }
    min_tax = min(tax_map.values())
    max_tax = max(tax_map.values())
    tax_savings = _q2(max_tax - min_tax)

    if profit == Decimal("0.00") or tax_llc == min_tax:
        recommended_key: Literal["llc", "scorp", "ccorp"] = "llc"
        selected_tax = tax_llc
        recommended_regime = translate("tax.llcName", locale=locale)
        qbi_applied = qbi_deduction_llc
        tax_advice = translate(
            "tax.adviceLlc",
            locale=locale,
            state=state_code,
            savings=f"{tax_savings:,.2f}",
        )
    elif tax_scorp == min_tax:
        recommended_key = "scorp"
        selected_tax = tax_scorp
        recommended_regime = translate("tax.scorpName", locale=locale)
        qbi_applied = qbi_deduction_scorp
        tax_advice = translate(
            "tax.adviceScorp",
            locale=locale,
            state=state_code,
            savings=f"{tax_savings:,.2f}",
            ficaSavings=f"{scorp_fica_savings:,.2f}",
        )
    else:
        recommended_key = "ccorp"
        selected_tax = tax_ccorp
        recommended_regime = translate("tax.ccorpName", locale=locale)
        qbi_applied = Decimal("0.00")
        tax_advice = translate(
            "tax.adviceCcorp",
            locale=locale,
            state=state_code,
            savings=f"{tax_savings:,.2f}",
        )
    _ = recommended_key

    net_profit = _q2(ebitda - selected_tax)
    net_margin = (
        ((net_profit / total_revenue) * Decimal("100")).quantize(PCT_Q, rounding=ROUND_HALF_UP)
        if total_revenue > Decimal("0")
        else Decimal("0.0")
    )

    if cash_on_hand_usd is not None and cash_on_hand_usd >= Decimal("0"):
        cash_on_hand = _q2(cash_on_hand_usd)
    else:
        cash_on_hand = max(Decimal("0.00"), net_profit)

    runway_months = (
        (cash_on_hand / total_opex).quantize(RATIO_Q, rounding=ROUND_HALF_UP)
        if total_opex > Decimal("0")
        else Decimal("0.00")
    )

    nexus_compliance = _compute_nexus_compliance(total_revenue, locale=locale)

    return FinancialSummary(
        gross_revenue_usd=total_revenue,
        opex_usd=total_opex,
        ebitda_usd=ebitda,
        expense_share_pct=expense_share,
        net_profit_usd=net_profit,
        net_margin_pct=net_margin,
        tax_llc_schedule_c_usd=tax_llc,
        tax_scorp_1120s_usd=tax_scorp,
        tax_ccorp_1120_usd=tax_ccorp,
        tax_savings_optimal_usd=tax_savings,
        recommended_regime=recommended_regime,
        tax_advice=tax_advice,
        runway_months=runway_months,
        cash_on_hand_usd=cash_on_hand,
        tax_deduction_details=UsTaxDeductionDetails(
            qbi_199a_deduction_usd=qbi_applied,
            se_tax_half_deduction_usd=se_half_deduction,
            scorp_reasonable_salary_usd=scorp_salary,
            scorp_fica_savings_usd=scorp_fica_savings,
            estimated_quarterly_tax_usd=_q2(selected_tax * Decimal("3")),
            state_code=state_code,
            state_corp_rate_pct=(state_corp_rate * Decimal("100")).quantize(
                PCT_Q, rounding=ROUND_HALF_UP
            ),
            state_personal_rate_pct=(state_personal_rate * Decimal("100")).quantize(
                PCT_Q, rounding=ROUND_HALF_UP
            ),
            law_references=translate("tax.ircLawsRef", locale=locale),
        ),
        category_breakdown=category_breakdown,
        nexus_compliance=nexus_compliance,
    )
