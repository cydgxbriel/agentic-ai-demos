"""Offline tests for the deterministic metric functions."""

import math

from src import metrics
from src.evaluate import evaluate
from src.dataset import EvalCase


def test_normalize_ignores_case_punctuation_whitespace():
    assert metrics.normalize("  Hello,   WORLD! ") == "hello world"


def test_exact_match_after_normalization():
    assert metrics.exact_match("Inward cheques clear T+1.", "inward cheques clear t1")
    assert not metrics.exact_match("clears T+2", "clears T+1")


def test_token_f1_partial_overlap():
    f1 = metrics.token_f1("the cat sat", "the cat ran")
    assert math.isclose(f1, 2 / 3, abs_tol=1e-9)


def test_token_f1_no_overlap_is_zero():
    assert metrics.token_f1("alpha beta", "gamma delta") == 0.0


def test_contains_all():
    assert metrics.contains_all("the limit is AED 50,000 daily", ["50,000"])
    assert not metrics.contains_all("no figure here", ["50,000"])


def test_self_consistency():
    assert metrics.self_consistency(["yes", "yes", "yes"]) == 1.0
    assert math.isclose(metrics.self_consistency(["yes", "yes", "no"]), 2 / 3)
    assert metrics.self_consistency([]) == 0.0


def test_pass_rate():
    assert metrics.pass_rate([True, True, False, False]) == 0.5
    assert metrics.pass_rate([]) == 0.0


def test_evaluate_detects_flaky_case():
    # Deterministic system -> perfect consistency, no flaky cases.
    def perfect(_q: str) -> str:
        return "anything"

    case = EvalCase(id="c1", question="q", reference="anything", must_include=[])
    report = evaluate(perfect, [case], samples=3)
    assert report.results[0].self_consistency == 1.0
    assert report.flaky == []
