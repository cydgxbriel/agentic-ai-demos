"""Prompt governance — 'linting' for prompts.

A small, explicit policy that every prompt must satisfy before it can be
registered or promoted. Encoding these as code (rather than review etiquette)
is what turns prompt engineering into a *governance framework*: the same checks
run locally, in CI, and at registration time.

All rules are pure functions of a ``PromptVersion`` so they are fully testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from .registry import GovernanceError, PromptVersion

# Phrases that signal a grounding / anti-hallucination instruction is present.
_SAFETY_MARKERS = (
    "do not invent",
    "if you don't know",
    "if you are unsure",
    "only use",
    "cite",
    "do not give financial advice",
)

_SECRET = re.compile(r"sk-[A-Za-z0-9]{20,}|api[_-]?key\s*[:=]", re.IGNORECASE)
_MAX_CHARS = 4000


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class GovernanceIssue:
    rule: str
    message: str
    severity: Severity


def lint(prompt: PromptVersion) -> list[GovernanceIssue]:
    """Return every governance violation. Empty list == compliant."""
    issues: list[GovernanceIssue] = []

    # 1. Ownership is mandatory (accountability).
    if not prompt.owner.strip():
        issues.append(GovernanceIssue("owner_required", "prompt has no owner", Severity.ERROR))

    # 2. Declared variables must match the template exactly (no silent drift).
    declared = set(prompt.required_vars)
    used = prompt.placeholders()
    if declared != used:
        issues.append(
            GovernanceIssue(
                "vars_mismatch",
                f"declared {sorted(declared)} but template uses {sorted(used)}",
                Severity.ERROR,
            )
        )

    # 3. A grounding / safety instruction must be present.
    lowered = prompt.template.lower()
    if not any(marker in lowered for marker in _SAFETY_MARKERS):
        issues.append(
            GovernanceIssue(
                "missing_safety_clause",
                "template lacks a grounding/anti-hallucination instruction",
                Severity.ERROR,
            )
        )

    # 4. No secrets baked into the prompt.
    if _SECRET.search(prompt.template):
        issues.append(
            GovernanceIssue("secret_in_prompt", "template appears to contain a secret", Severity.ERROR)
        )

    # 5. Length budget (cost / context discipline).
    if len(prompt.template) > _MAX_CHARS:
        issues.append(
            GovernanceIssue(
                "too_long",
                f"template is {len(prompt.template)} chars (limit {_MAX_CHARS})",
                Severity.WARNING,
            )
        )

    return issues


def assert_compliant(prompt: PromptVersion) -> None:
    """Raise ``GovernanceError`` if the prompt has any blocking (ERROR) issue."""
    errors = [i for i in lint(prompt) if i.severity is Severity.ERROR]
    if errors:
        detail = "; ".join(f"{i.rule}: {i.message}" for i in errors)
        raise GovernanceError(detail)
