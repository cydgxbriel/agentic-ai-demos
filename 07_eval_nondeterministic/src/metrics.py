"""Pure, deterministic metrics for scoring LLM output.

No LLM, no I/O — every function here is a pure transform, so the metrics
themselves are unit-tested and trustworthy. The LLM-as-judge metric (which *is*
non-deterministic) lives separately in ``judge.py``.
"""

from __future__ import annotations

import re
import string
from collections import Counter

_WS = re.compile(r"\s+")
_PUNCT = str.maketrans("", "", string.punctuation)


def normalize(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace — for fair comparison."""
    return _WS.sub(" ", text.lower().translate(_PUNCT)).strip()


def exact_match(pred: str, ref: str) -> bool:
    """True if prediction equals reference after normalization."""
    return normalize(pred) == normalize(ref)


def token_f1(pred: str, ref: str) -> float:
    """SQuAD-style token overlap F1 between prediction and reference (0..1)."""
    p_tokens = normalize(pred).split()
    r_tokens = normalize(ref).split()
    if not p_tokens or not r_tokens:
        return float(p_tokens == r_tokens)  # 1.0 only if both empty
    common = Counter(p_tokens) & Counter(r_tokens)
    num_same = sum(common.values())
    if num_same == 0:
        return 0.0
    precision = num_same / len(p_tokens)
    recall = num_same / len(r_tokens)
    return 2 * precision * recall / (precision + recall)


def contains_all(pred: str, required: list[str]) -> bool:
    """True if every required keyword appears in the (normalized) prediction."""
    norm = normalize(pred)
    return all(normalize(k) in norm for k in required)


def self_consistency(samples: list[str]) -> float:
    """How stable the system is: fraction of samples equal to the modal answer.

    1.0 means every sample agreed (fully deterministic for this input); a low
    value flags an input where the model wobbles and needs attention.
    """
    if not samples:
        return 0.0
    normalized = [normalize(s) for s in samples]
    modal_count = Counter(normalized).most_common(1)[0][1]
    return modal_count / len(normalized)


def pass_rate(results: list[bool]) -> float:
    """Fraction of True results."""
    return (sum(results) / len(results)) if results else 0.0


def mean(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0
