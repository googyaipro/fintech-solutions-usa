"""Parsers for OFX/QFX/QBO (SGML & XML), US Bank CSV (Mercury/Chase/Stripe), and JSON."""

from __future__ import annotations

import csv
import io
import json
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from charset_normalizer import from_bytes

_FORBIDDEN_KEYS = frozenset({"__proto__", "constructor", "prototype"})
_MAX_CSV_FIELD_SIZE = 65_536
csv.field_size_limit(_MAX_CSV_FIELD_SIZE)

_STMTTRN_RE = re.compile(r"<STMTTRN>(.*?)</STMTTRN>", re.DOTALL | re.IGNORECASE)
_OFX_TAG_RE = re.compile(r"<([A-Z0-9_]+)>\s*([^<\r\n]+)", re.IGNORECASE)
_CURDEF_RE = re.compile(r"<CURDEF>\s*([A-Z]{3})", re.IGNORECASE)
_US_DATE_SLASH_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")

_OFX_DEBIT_TYPES = frozenset({"DEBIT", "CHECK", "PAYMENT", "FEE", "SRVCHG", "ATM", "POS", "CASH"})


def decode_statement_bytes(raw_bytes: bytes) -> str:
    """Decode raw bank statement bytes handling UTF-8 BOM, Windows-1252, and Latin-1 safely."""
    if b"\x00" in raw_bytes:
        raise ValueError("Binary NUL byte detected in statement payload")
    best = from_bytes(raw_bytes).best()
    decoded = str(best) if best is not None else raw_bytes.decode("utf-8", errors="replace")
    if "\x00" in decoded:
        raise ValueError("NUL character detected in decoded statement")
    return decoded


def _classify_us_category(tx_type: str, text: str) -> str:
    """Map US bank transaction descriptions into standard US GAAP / QuickBooks categories."""
    low = text.lower()
    if tx_type == "INCOME":
        return "B2B Revenue"
    if any(tok in low for tok in ("payroll", "w-2", "gusto", "adp", "rippling", "salary", "wages")):
        return "Payroll & W-2 Wages"
    if any(tok in low for tok in ("fica", "futa", "irs", "eftps", "payroll tax", "state tax")):
        return "Payroll Taxes (FICA/FUTA)"
    if any(
        tok in low
        for tok in ("1099", "contractor", "freelance", "upwork", "consultant", "consulting")
    ):
        return "Contractor Services (1099-NEC)"
    if any(
        tok in low
        for tok in ("marketing", "google ads", "meta ads", "facebook ads", "linkedin", "hubspot")
    ):
        return "Marketing & Advertising"
    if any(
        tok in low
        for tok in (
            "aws",
            "gcp",
            "azure",
            "cloudflare",
            "github",
            "vercel",
            "openai",
            "saas",
            "stripe",
        )
    ):
        return "Cloud & SaaS Infrastructure"
    if any(tok in low for tok in ("wework", "rent", "lease", "office", "coworking")):
        return "Office Rent"
    if any(
        tok in low for tok in ("legal", "attorney", "cpa", "accounting", "delaware", "franchise")
    ):
        return "Legal & CPA Services"
    return "Other Operating Expenses"


def _normalize_ofx_date(raw_dt: str) -> str:
    """Convert OFX DTPOSTED (YYYYMMDD...) into ISO YYYY-MM-DD."""
    digits = "".join(ch for ch in raw_dt.strip() if ch.isdigit())
    if len(digits) >= 8:
        return f"{digits[0:4]}-{digits[4:6]}-{digits[6:8]}"
    return raw_dt.strip()


def _normalize_csv_date(raw_dt: str) -> str:
    """Convert US MM/DD/YYYY dates to ISO YYYY-MM-DD when applicable."""
    cleaned = raw_dt.strip()
    match = _US_DATE_SLASH_RE.match(cleaned)
    if match:
        month, day, year = match.groups()
        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
    return cleaned


def parse_ofx_statement(text: str) -> list[dict[str, Any]]:
    """Parse OFX 1.x SGML and OFX 2.x XML (OFX/QFX/QBO) statements into normalized records."""
    if not text or ("<OFX>" not in text.upper() and "<STMTTRN>" not in text.upper()):
        return []

    cur_match = _CURDEF_RE.search(text)
    default_currency = cur_match.group(1).upper() if cur_match else "USD"

    transactions: list[dict[str, Any]] = []
    for idx, block in enumerate(_STMTTRN_RE.findall(text), start=1):
        fields: dict[str, str] = {}
        for tag, val in _OFX_TAG_RE.findall(block):
            tag_upper = tag.strip().upper()
            if tag_upper.lower() not in _FORBIDDEN_KEYS:
                fields[tag_upper] = val.strip()

        raw_amt = fields.get("TRNAMT", "").replace(",", "").strip()
        trntype = fields.get("TRNTYPE", "").upper()
        if not raw_amt:
            continue

        is_negative = raw_amt.startswith("-")
        abs_amt = raw_amt.lstrip("+-").strip()
        if is_negative or trntype in _OFX_DEBIT_TYPES:
            tx_type = "EXPENSE"
        else:
            tx_type = "INCOME"

        fitid = fields.get("FITID") or f"OFX-{idx}"
        name = fields.get("NAME") or "Unknown"
        memo = fields.get("MEMO") or ""
        combined_desc = f"{name} {memo}".strip()
        currency = fields.get("CURRENCY", default_currency).upper()

        transactions.append(
            {
                "tx_id": fitid if fitid.startswith("OFX-") else f"OFX-{fitid}",
                "date": _normalize_ofx_date(fields.get("DTPOSTED", "")),
                "type": tx_type,
                "amount": abs_amt,
                "currency": currency,
                "category": _classify_us_category(tx_type, combined_desc),
                "counterparty": name,
                "description": memo or name,
            }
        )

    return transactions


def _normalize_csv_row(row: dict[str, Any], idx: int) -> dict[str, Any]:
    """Normalize both canonical CSV rows and Mercury/Chase/Stripe US bank CSV exports."""
    lower_map = {k.lower(): k for k in row}

    if "type" in lower_map and "amount" in lower_map and "currency" in lower_map:
        normalized = dict(row)
        date_key = lower_map["date"] if "date" in lower_map else None
        if date_key and isinstance(normalized.get(date_key), str):
            normalized[date_key] = _normalize_csv_date(normalized[date_key])
        return normalized

    raw_date = (
        row.get(lower_map.get("date", ""))
        or row.get(lower_map.get("posting date", ""))
        or row.get(lower_map.get("transaction date", ""))
        or ""
    )
    raw_amount = (
        row.get(lower_map.get("amount", ""))
        or row.get(lower_map.get("gross", ""))
        or row.get(lower_map.get("net", ""))
        or ""
    )
    raw_type = row.get(lower_map.get("type", "")) or row.get(lower_map.get("details", "")) or ""
    raw_desc = (
        row.get(lower_map.get("description", ""))
        or row.get(lower_map.get("memo", ""))
        or row.get(lower_map.get("name", ""))
        or ""
    )
    raw_cp = (
        row.get(lower_map.get("counterparty", ""))
        or row.get(lower_map.get("name", ""))
        or row.get(lower_map.get("merchant", ""))
        or raw_desc
        or "Unknown"
    )
    raw_cat = row.get(lower_map.get("category", "")) or ""
    raw_cur = row.get(lower_map.get("currency", ""))
    currency = (
        str(raw_cur).strip().upper() if "currency" in lower_map and raw_cur is not None else "USD"
    )

    amt_str = str(raw_amount).replace("$", "").replace(",", "").strip()
    tx_type = str(raw_type).strip().upper()
    if tx_type not in ("INCOME", "EXPENSE"):
        try:
            amt_num = Decimal(amt_str)
            if amt_num < Decimal("0"):
                tx_type = "EXPENSE"
                amt_str = str(abs(amt_num))
            elif tx_type in ("DEBIT", "ACH DEBIT", "WIRE OUT", "CARD", "FEE"):
                tx_type = "EXPENSE"
            else:
                tx_type = "INCOME"
        except (InvalidOperation, ValueError):
            pass

    category = (
        str(raw_cat).strip()
        if raw_cat
        else _classify_us_category(tx_type or "EXPENSE", f"{raw_cp} {raw_desc}")
    )

    return {
        "tx_id": row.get(lower_map.get("tx_id", ""))
        or row.get(lower_map.get("id", ""))
        or f"CSV-{idx}",
        "date": _normalize_csv_date(str(raw_date)),
        "type": tx_type,
        "amount": amt_str,
        "currency": currency,
        "category": category,
        "counterparty": str(raw_cp),
        "description": str(raw_desc),
    }


def parse_csv_statement(text: str) -> list[dict[str, Any]]:
    """Parse UTF-8 US CSV bank statement rows cleanly with bounded field safety."""
    if "\x00" in text:
        raise ValueError("Binary NUL byte detected in CSV statement")
    try:
        reader = csv.DictReader(io.StringIO(text.strip()))
        rows: list[dict[str, Any]] = []
        for idx, row in enumerate(reader, start=1):
            cleaned = {
                k.strip(): (v.strip() if isinstance(v, str) else v)
                for k, v in row.items()
                if k and k.strip() not in _FORBIDDEN_KEYS
            }
            if cleaned:
                rows.append(_normalize_csv_row(cleaned, idx))
        return rows
    except csv.Error as exc:
        raise ValueError(f"Malformed CSV statement: {exc}") from exc


def extract_raw_transactions(payload: Any, *, _depth: int = 0) -> list[Any]:
    """Normalize arbitrary JSON, OFX/QFX/QBO wrapper, or CSV string into transaction list."""
    if payload is None or _depth > 2:
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, str):
        stripped = payload.strip()
        upper = stripped.upper()
        if "<OFX>" in upper or "<STMTTRN>" in upper:
            return parse_ofx_statement(stripped)
        if stripped.startswith(("[", "{")):
            try:
                nested = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError("Malformed JSON statement") from exc
            return extract_raw_transactions(nested, _depth=_depth + 1)
        return parse_csv_statement(stripped)
    if isinstance(payload, dict):
        if isinstance(payload.get("raw_ofx"), str):
            return parse_ofx_statement(payload["raw_ofx"])
        if isinstance(payload.get("text"), str) and (
            "<OFX>" in payload["text"].upper() or "<STMTTRN>" in payload["text"].upper()
        ):
            return parse_ofx_statement(payload["text"])
        if isinstance(payload.get("transactions"), list):
            return list(payload["transactions"])
        if "tx_id" in payload or "amount" in payload:
            return [payload]
    return []
