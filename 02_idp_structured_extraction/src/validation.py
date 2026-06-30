"""Deterministic business validation + confidence gating.

The LLM gives us *shape* (``schema.py``). This module gives us *trust*: we
re-check the arithmetic ourselves and decide whether a document can be
auto-posted (straight-through processing) or must go to a human.

Everything here is a pure function — no LLM, no I/O — so it is fully unit
tested and behaves identically every run. This is the deterministic core that
makes a non-deterministic extractor safe to put in front of money.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from enum import Enum

from .schema import InvoiceExtraction

# Absolute tolerance for monetary comparisons (rounding on printed documents).
_MONEY_ABS_TOL = 0.01


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class Decision(str, Enum):
    AUTO_APPROVE = "auto_approve"  # straight-through processing
    NEEDS_REVIEW = "needs_review"  # route to a human (HITL)
    REJECT = "reject"  # structurally unusable


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    severity: Severity


def _money_close(a: float, b: float) -> bool:
    return math.isclose(a, b, abs_tol=_MONEY_ABS_TOL)


def validate_invoice(
    inv: InvoiceExtraction, *, today: date | None = None
) -> list[ValidationIssue]:
    """Return every business-rule violation found. Empty list == clean."""
    today = today or date.today()
    issues: list[ValidationIssue] = []

    # 1. Line items must reconcile to the subtotal.
    line_sum = round(sum(item.amount for item in inv.line_items), 2)
    if inv.line_items and not _money_close(line_sum, inv.subtotal):
        issues.append(
            ValidationIssue(
                "subtotal_mismatch",
                f"line items sum to {line_sum} but subtotal is {inv.subtotal}",
                Severity.ERROR,
            )
        )

    # 2. Each line item's amount should equal quantity * unit_price.
    for i, item in enumerate(inv.line_items):
        expected = round(item.quantity * item.unit_price, 2)
        if not _money_close(expected, item.amount):
            issues.append(
                ValidationIssue(
                    "line_item_math",
                    f"line {i}: {item.quantity} x {item.unit_price} = {expected}, "
                    f"printed amount is {item.amount}",
                    Severity.WARNING,
                )
            )

    # 3. subtotal + tax must equal total.
    if not _money_close(inv.subtotal + inv.tax, inv.total):
        issues.append(
            ValidationIssue(
                "total_mismatch",
                f"subtotal {inv.subtotal} + tax {inv.tax} != total {inv.total}",
                Severity.ERROR,
            )
        )

    # 4. Total must be positive.
    if inv.total <= 0:
        issues.append(
            ValidationIssue("nonpositive_total", "total must be > 0", Severity.ERROR)
        )

    # 5. Invoice date must not be in the future.
    if inv.invoice_date > today:
        issues.append(
            ValidationIssue(
                "future_date",
                f"invoice_date {inv.invoice_date} is in the future",
                Severity.WARNING,
            )
        )

    return issues


def decide(
    inv: InvoiceExtraction,
    issues: list[ValidationIssue],
    *,
    min_confidence: float = 0.85,
) -> Decision:
    """Route the document.

    - Any ERROR  -> NEEDS_REVIEW (a human must look; we never auto-post a
      document whose numbers don't add up).
    - Low model confidence -> NEEDS_REVIEW.
    - Otherwise -> AUTO_APPROVE (straight-through).

    ``REJECT`` is reserved for documents so broken they shouldn't even reach a
    reviewer; here we treat 2+ ERRORs as structurally unusable.
    """
    errors = [i for i in issues if i.severity is Severity.ERROR]

    if len(errors) >= 2:
        return Decision.REJECT
    if errors:
        return Decision.NEEDS_REVIEW
    if inv.overall_confidence < min_confidence:
        return Decision.NEEDS_REVIEW
    return Decision.AUTO_APPROVE
