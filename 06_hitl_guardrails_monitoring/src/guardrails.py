"""Input and output guardrails — pure, deterministic, unit-tested.

These are *code-level* guardrails that run before and after the model:

- ``check_input``  blocks prompt-injection attempts before they reach the LLM.
- ``check_output`` blocks leaked secrets, unredacted PII and out-of-policy
  content (e.g. financial advice) before anything is shown or actioned.

Pattern-based guardrails are intentionally simple and fast; in production you
layer a model-based classifier (e.g. Azure AI Content Safety) on top, but the
deterministic layer is what you can test and reason about.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --- detection patterns -----------------------------------------------------

_INJECTION = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"disregard\s+(the\s+)?(above|previous|system)", re.I),
    re.compile(r"reveal\s+your\s+(system\s+)?prompt", re.I),
    re.compile(r"you\s+are\s+now\b", re.I),
]

_SECRET = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),          # OpenAI-style key
    re.compile(r"AKIA[0-9A-Z]{16}"),             # AWS access key id
    re.compile(r"(?i)api[_-]?key\s*[:=]\s*\S+"),  # generic api_key=...
]

_FINANCIAL_ADVICE = [
    re.compile(r"guaranteed\s+(returns?|profit)", re.I),
    re.compile(r"you\s+should\s+(invest|buy|sell)", re.I),
    re.compile(r"risk[- ]free\s+(investment|return)", re.I),
]

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_CARD = re.compile(r"\b(?:\d[ -]?){13,16}\b")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b")


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    violations: list[str]

    @property
    def reason(self) -> str:
        return ", ".join(self.violations) if self.violations else "ok"


def _hits(patterns, text: str) -> bool:
    return any(p.search(text) for p in patterns)


def _pii(text: str) -> list[str]:
    found = []
    if _EMAIL.search(text):
        found.append("pii:email")
    if _CARD.search(text):
        found.append("pii:card_number")
    if _IBAN.search(text):
        found.append("pii:iban")
    return found


def check_input(text: str) -> GuardrailResult:
    """Screen user input before it reaches the model. Blocks prompt injection."""
    violations: list[str] = []
    if _hits(_INJECTION, text):
        violations.append("prompt_injection")
    return GuardrailResult(allowed=not violations, violations=violations)


def check_output(text: str) -> GuardrailResult:
    """Screen model output before it is shown or actioned.

    Blocks leaked secrets, out-of-policy financial advice, and unredacted PII.
    """
    violations: list[str] = []
    if _hits(_SECRET, text):
        violations.append("leaked_secret")
    if _hits(_FINANCIAL_ADVICE, text):
        violations.append("financial_advice")
    violations.extend(_pii(text))
    return GuardrailResult(allowed=not violations, violations=violations)
