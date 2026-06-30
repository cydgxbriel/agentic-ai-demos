"""A tiny golden dataset.

In a real project this grows from production traffic + reviewer labels and is
versioned alongside the code so every change is measured against the same bar.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class EvalCase:
    id: str
    question: str
    reference: str  # the golden answer
    context: str = ""  # grounding passage, for faithfulness judging
    must_include: list[str] = field(default_factory=list)


GOLDEN: list[EvalCase] = [
    EvalCase(
        id="clearing-sla",
        question="What is the clearing SLA for an inward cheque?",
        reference="Inward cheques clear T+1.",
        context="Inward cheques clear T+1; amounts over AED 500,000 need dual approval.",
        must_include=["T+1"],
    ),
    EvalCase(
        id="transfer-limit",
        question="What is the daily outbound transfer limit for a retail account?",
        reference="AED 50,000 per day.",
        context="Daily outbound transfer limit for retail accounts is AED 50,000.",
        must_include=["50,000"],
    ),
    EvalCase(
        id="dual-approval",
        question="When does a cheque need dual approval?",
        reference="When the amount is over AED 500,000.",
        context="Inward cheques clear T+1; amounts over AED 500,000 need dual approval.",
        must_include=["500,000"],
    ),
]
