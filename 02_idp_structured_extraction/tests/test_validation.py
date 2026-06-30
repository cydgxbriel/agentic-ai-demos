"""Offline tests for the deterministic validation + routing core.

No Azure key or network needed — this is exactly the part of an IDP pipeline
you *can* and *should* test deterministically.
"""

from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from src.schema import InvoiceExtraction, LineItem
from src.validation import Decision, Severity, decide, validate_invoice


def make_invoice(**overrides) -> InvoiceExtraction:
    base = dict(
        invoice_number="INV-1",
        vendor_name="ACME LLC",
        invoice_date=date(2026, 1, 10),
        currency="AED",
        line_items=[
            LineItem(description="Consulting", quantity=1, unit_price=1000.0, amount=1000.0),
            LineItem(description="License", quantity=2, unit_price=250.0, amount=500.0),
        ],
        subtotal=1500.0,
        tax=75.0,
        total=1575.0,
        overall_confidence=0.95,
    )
    base.update(overrides)
    return InvoiceExtraction(**base)


def test_clean_invoice_auto_approves():
    inv = make_invoice()
    issues = validate_invoice(inv, today=date(2026, 2, 1))
    assert issues == []
    assert decide(inv, issues) is Decision.AUTO_APPROVE


def test_subtotal_mismatch_is_error_and_needs_review():
    inv = make_invoice(subtotal=1400.0, total=1475.0)  # keeps total = subtotal + tax
    issues = validate_invoice(inv)
    codes = {i.code for i in issues}
    assert "subtotal_mismatch" in codes
    assert any(i.severity is Severity.ERROR for i in issues)
    assert decide(inv, issues) is Decision.NEEDS_REVIEW


def test_two_errors_reject():
    # Break both the subtotal reconciliation and the total reconciliation.
    inv = make_invoice(subtotal=1400.0, tax=75.0, total=9999.0)
    issues = validate_invoice(inv)
    errors = [i for i in issues if i.severity is Severity.ERROR]
    assert len(errors) >= 2
    assert decide(inv, issues) is Decision.REJECT


def test_low_confidence_needs_review_even_when_clean():
    inv = make_invoice(overall_confidence=0.50)
    issues = validate_invoice(inv, today=date(2026, 2, 1))
    assert issues == []
    assert decide(inv, issues, min_confidence=0.85) is Decision.NEEDS_REVIEW


def test_future_date_is_warning_not_blocking():
    future = date.today() + timedelta(days=5)
    inv = make_invoice(invoice_date=future)
    issues = validate_invoice(inv)
    assert {i.code for i in issues} == {"future_date"}
    assert all(i.severity is Severity.WARNING for i in issues)
    assert decide(inv, issues) is Decision.AUTO_APPROVE


def test_line_item_math_warning():
    inv = make_invoice(
        line_items=[
            LineItem(description="X", quantity=3, unit_price=10.0, amount=25.0),  # should be 30
        ],
        subtotal=25.0,
        tax=0.0,
        total=25.0,
    )
    issues = validate_invoice(inv)
    assert "line_item_math" in {i.code for i in issues}


def test_currency_normalised_and_validated():
    assert make_invoice(currency="usd").currency == "USD"
    with pytest.raises(ValidationError):
        make_invoice(currency="DOLLAR")


def test_blank_vendor_rejected_by_schema():
    with pytest.raises(ValidationError):
        make_invoice(vendor_name="   ")
