"""Evaluation runner.

The key idea for *non-deterministic* systems: run each case **N times** and
measure not just whether it's correct, but how *stable* it is. A case that is
right 1-in-3 runs is a different problem from one that is consistently wrong,
and you can only see the difference by sampling.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from . import metrics
from .dataset import GOLDEN, EvalCase

# A system under test maps a question to an answer string. It may be a LangGraph
# agent, a RAG chain, or a stub — the runner doesn't care.
SystemFn = Callable[[str], str]


@dataclass
class CaseResult:
    case_id: str
    exact_match_rate: float
    mean_f1: float
    keyword_pass_rate: float
    self_consistency: float
    samples: list[str]


@dataclass
class Report:
    results: list[CaseResult]

    @property
    def mean_f1(self) -> float:
        return metrics.mean([r.mean_f1 for r in self.results])

    @property
    def mean_consistency(self) -> float:
        return metrics.mean([r.self_consistency for r in self.results])

    @property
    def flaky(self) -> list[str]:
        """Cases that wobble between runs — the ones worth debugging first."""
        return [r.case_id for r in self.results if r.self_consistency < 1.0]

    def summary(self) -> dict:
        return {
            "cases": len(self.results),
            "mean_f1": round(self.mean_f1, 3),
            "mean_self_consistency": round(self.mean_consistency, 3),
            "flaky_cases": self.flaky,
        }


def evaluate_case(system: SystemFn, case: EvalCase, samples: int = 3) -> CaseResult:
    outputs = [system(case.question) for _ in range(samples)]
    return CaseResult(
        case_id=case.id,
        exact_match_rate=metrics.pass_rate([metrics.exact_match(o, case.reference) for o in outputs]),
        mean_f1=metrics.mean([metrics.token_f1(o, case.reference) for o in outputs]),
        keyword_pass_rate=metrics.pass_rate(
            [metrics.contains_all(o, case.must_include) for o in outputs]
        ),
        self_consistency=metrics.self_consistency(outputs),
        samples=outputs,
    )


def evaluate(
    system: SystemFn, dataset: list[EvalCase] | None = None, samples: int = 3
) -> Report:
    cases = dataset if dataset is not None else GOLDEN
    return Report(results=[evaluate_case(system, c, samples) for c in cases])


if __name__ == "__main__":  # pragma: no cover - runnable demo with a fake system
    import json
    import random

    answers = {
        "What is the clearing SLA for an inward cheque?": "Inward cheques clear T+1.",
        "What is the daily outbound transfer limit for a retail account?": "AED 50,000 per day.",
        "When does a cheque need dual approval?": [
            "When the amount is over AED 500,000.",
            "For amounts above AED 500,000.",  # a paraphrase -> lowers self-consistency
        ],
    }

    def flaky_system(question: str) -> str:
        value = answers.get(question, "I don't know.")
        return random.choice(value) if isinstance(value, list) else value

    report = evaluate(flaky_system, samples=4)
    print(json.dumps(report.summary(), indent=2))
