"""Tests for OFX/QFX/QBO (SGML & XML), US Bank CSV (Mercury/Chase), and JSON parsers."""

from __future__ import annotations

import pytest

from fintech_core.services.parser_us import (
    decode_statement_bytes,
    extract_raw_transactions,
    parse_csv_statement,
    parse_ofx_statement,
)


def test_parse_ofx_sgml_and_xml_statements() -> None:
    """Parse both OFX 1.x SGML and OFX 2.x XML bank statements accurately."""
    ofx_sgml = """OFXHEADER:100
<OFX>
<BANKMSGSRSV1><STMTTRNRS><STMTRS><CURDEF>USD<BANKTRANLIST>
<STMTTRN>
<TRNTYPE>CREDIT
<DTPOSTED>20261102120000
<TRNAMT>45000.00
<FITID>101
<NAME>Stripe Payout
<MEMO>Enterprise SaaS settlement
</STMTTRN>
<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20261105
<TRNAMT>-12500.00
<FITID>102
<NAME>Amazon Web Services
<MEMO>AWS cloud hosting
</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1>
</OFX>"""
    txs = parse_ofx_statement(ofx_sgml)
    assert len(txs) == 2
    assert txs[0]["type"] == "INCOME"
    assert txs[0]["date"] == "2026-11-02"
    assert txs[0]["amount"] == "45000.00"
    assert txs[1]["type"] == "EXPENSE"
    assert txs[1]["category"] == "Cloud & SaaS Infrastructure"

    ofx_xml = """<?xml version="1.0" encoding="UTF-8"?>
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><CURDEF>EUR</CURDEF><BANKTRANLIST>
<STMTTRN><TRNTYPE>DEBIT</TRNTYPE><DTPOSTED>20261110</DTPOSTED><TRNAMT>-2400.00</TRNAMT>
<FITID>XML-9</FITID><NAME>Alex Contractor</NAME><MEMO>1099-NEC consulting</MEMO></STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"""
    xml_txs = extract_raw_transactions(ofx_xml)
    assert len(xml_txs) == 1
    assert xml_txs[0]["currency"] == "EUR"
    assert xml_txs[0]["category"] == "Contractor Services (1099-NEC)"


def test_parse_us_bank_csv_normalizes_mercury_and_chase_columns() -> None:
    """Normalize US bank CSV with MM/DD/YYYY dates and signed Amount values."""
    csv_text = (
        "Posting Date,Description,Amount,Category\n"
        "11/03/2026,Stripe Settlement,25000.00,\n"
        "11/09/2026,Gusto Payroll Run,-9500.00,\n"
    )
    rows = parse_csv_statement(csv_text)
    assert len(rows) == 2
    assert rows[0]["date"] == "2026-11-03"
    assert rows[0]["type"] == "INCOME"
    assert rows[0]["currency"] == "USD"
    assert rows[1]["type"] == "EXPENSE"
    assert rows[1]["amount"] == "9500.00"
    assert rows[1]["category"] == "Payroll & W-2 Wages"


def test_decode_rejects_nul_bytes_and_extract_blocks_prototype_pollution() -> None:
    """Reject binary NUL bytes and strip __proto__ / constructor keys."""
    with pytest.raises(ValueError):
        decode_statement_bytes(b"clean\x00evil")

    csv_polluted = (
        "tx_id,date,type,amount,currency,__proto__,constructor\n"
        "1,2026-11-01,INCOME,100,USD,bad,bad\n"
    )
    rows = parse_csv_statement(csv_polluted)
    assert "__proto__" not in rows[0]
    assert "constructor" not in rows[0]
