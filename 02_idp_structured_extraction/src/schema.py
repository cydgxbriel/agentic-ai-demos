"""Typed schema for invoice extraction.

This module defines *only the shape* of the data we expect an LLM to return.
Business rules (arithmetic consistency, confidence gating) live in
``validation.py`` so that the schema stays a pure, reusable contract.

The same pattern applies to any Intelligent Document Processing (IDP) target —
invoices, cheques, KYC forms, contracts — only the fields change.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator


class LineItem(BaseModel):
    """A single billed line on the invoice."""

    description: str = Field(..., description="Free-text description of the item.")
    quantity: float = Field(..., ge=0, description="Units billed.")
    unit_price: float = Field(..., ge=0, description="Price per unit.")
    amount: float = Field(..., ge=0, description="quantity * unit_price as printed.")


class InvoiceExtraction(BaseModel):
    """Structured representation of an invoice extracted from raw OCR text.

    ``overall_confidence`` is the model's *self-reported* confidence. We never
    trust it on its own — it only feeds the routing decision *after* the
    deterministic checks in ``validation.py`` have run.
    """

    invoice_number: str = Field(..., description="Vendor's invoice identifier.")
    vendor_name: str = Field(..., description="Legal name of the issuing vendor.")
    invoice_date: date = Field(..., description="Date the invoice was issued.")
    currency: str = Field(..., description="ISO 4217 currency code, e.g. AED, USD.")
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: float = Field(..., ge=0, description="Sum of line item amounts before tax.")
    tax: float = Field(..., ge=0, description="Total tax applied.")
    total: float = Field(..., ge=0, description="Grand total payable.")
    overall_confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Model self-reported confidence, 0..1."
    )

    @field_validator("currency")
    @classmethod
    def _currency_is_iso4217(cls, value: str) -> str:
        code = value.strip().upper()
        if len(code) != 3 or not code.isalpha():
            raise ValueError("currency must be a 3-letter ISO 4217 code")
        return code

    @field_validator("invoice_number", "vendor_name")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("must not be blank")
        return value.strip()
