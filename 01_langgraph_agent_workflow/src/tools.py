"""Tools the agent can call.

Kept deterministic and offline (no network) so the only non-deterministic part
of the demo is the LLM itself. In a real system these would wrap corporate APIs.
"""

from __future__ import annotations

from langchain_core.tools import tool

# A tiny static FX table so the demo is reproducible.
_RATES = {
    ("USD", "AED"): 3.6725,
    ("EUR", "AED"): 3.99,
    ("AED", "USD"): 0.2723,
}

# A stand-in for a knowledge base / policy store.
_KB = {
    "transfer limit": "Daily outbound transfer limit for retail accounts is AED 50,000.",
    "cheque clearing": "Inward cheques clear T+1; amounts over AED 500,000 need dual approval.",
}


@tool
def get_exchange_rate(base: str, quote: str) -> float:
    """Return the FX rate to convert one unit of `base` into `quote` (ISO 4217 codes)."""
    key = (base.strip().upper(), quote.strip().upper())
    if key not in _RATES:
        raise ValueError(f"no rate for {key}; known pairs: {list(_RATES)}")
    return _RATES[key]


@tool
def convert_currency(amount: float, base: str, quote: str) -> float:
    """Convert `amount` from `base` currency to `quote` currency."""
    return round(amount * get_exchange_rate.invoke({"base": base, "quote": quote}), 2)


@tool
def search_policy(query: str) -> str:
    """Look up an internal policy by keyword. Returns the matching policy text."""
    q = query.lower()
    for key, value in _KB.items():
        if key in q:
            return value
    return "No matching policy found."


ALL_TOOLS = [get_exchange_rate, convert_currency, search_policy]
