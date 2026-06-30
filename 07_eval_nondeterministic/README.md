# 07 · Evaluating Non-Deterministic Output

> **JD responsibility:** *Conduct model evaluation, testing, and debugging of
> non-deterministic outputs.*

A small evaluation harness built around one idea: for a non-deterministic system you must
measure **stability as well as correctness**. Each case is run *N* times so you can tell a
consistently-wrong answer (a prompt/data problem) from a flaky one (a determinism problem) —
they need different fixes.

## Flow

```mermaid
flowchart LR
    DS[(Golden dataset)] --> R[Run system N times per case]
    R --> M[Deterministic metrics<br/>exact-match · token-F1 · keywords · self-consistency]
    R --> J[LLM-as-judge<br/>faithfulness / groundedness]
    M --> AGG[Aggregate report<br/>+ flaky-case list]
    J --> AGG
```

## What it measures

| Metric | File | Tells you |
|--------|------|-----------|
| exact-match / token-F1 | `src/metrics.py` | How close the answer is to a golden reference. |
| keyword pass | `src/metrics.py` | Whether required facts (e.g. `"T+1"`) are present. |
| **self-consistency** | `src/metrics.py` | How often the *N* samples agree — the determinism signal. |
| **faithfulness** | `src/judge.py` | For free-form answers: is every claim supported by the context? (LLM-as-judge) |

`Report.flaky` lists the cases whose samples disagree — your debugging queue.

## Run

```bash
pip install -r requirements.txt
pytest                  # metric functions, offline
python -m src.evaluate  # runs a built-in flaky fake system and prints the report
```

The built-in demo uses a deliberately flaky stub, so you can see `self_consistency < 1.0`
and the case surface in `flaky_cases` without needing a model.

## Debugging non-deterministic outputs — the playbook

1. **Pin the knobs:** `temperature=0`, fixed `seed` where supported, pinned model + library
   versions. Removes avoidable variance first.
2. **Sample to quantify:** run N times and look at `self_consistency` before assuming a fix worked.
3. **Separate the two failure modes:** consistently wrong → prompt/grounding/data; flaky →
   determinism (sampling, tool order, retrieval nondeterminism).
4. **Snapshot the inputs:** log prompt + context + output per run so a flaky case is reproducible.
5. **Regression-gate:** keep the golden set in CI and fail the build if `mean_f1` or
   `self_consistency` drops.

## How I'd productionize

- Grow the dataset from real traffic + reviewer labels (the `NEEDS_REVIEW` queue in
  [`02_idp_structured_extraction`](../02_idp_structured_extraction/) and
  [`06_hitl_guardrails_monitoring`](../06_hitl_guardrails_monitoring/) is the source).
- Calibrate the LLM-judge against human labels before trusting it; track judge-vs-human agreement.
- A **LoRA fine-tuned judge** specialized for faithfulness is a natural next step for cost and consistency.
