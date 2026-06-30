# 03 · Prompt Engineering & Governance

> **JD responsibility:** *Implement prompt engineering and governance frameworks.*

Prompts treated as **governed, versioned artifacts** instead of strings scattered through the
code. Every prompt has a name, version, owner and declared variables, is rendered through one
validated path, and must pass a **governance "lint"** before it can enter the catalog.

## Flow

```mermaid
flowchart LR
    A[Author writes PromptVersion] --> B[governance.lint]
    B -->|errors| R[Rejected<br/>GovernanceError]
    B -->|clean| C[Registry.register]
    C --> D[catalog: name @ version]
    D --> E[app: REGISTRY.get.render]
```

## Governance rules (all in `src/governance.py`)

| Rule | Severity | Why |
|------|----------|-----|
| `owner_required` | error | Every prompt is accountable to someone. |
| `vars_mismatch` | error | Declared variables must match the template exactly — no silent drift. |
| `missing_safety_clause` | error | A grounding / anti-hallucination instruction must be present. |
| `secret_in_prompt` | error | No credentials baked into prompts. |
| `too_long` | warning | Context/cost discipline. |

The same `lint()` runs locally, in CI, and inside `register()`, so a non-compliant prompt
cannot reach production by any path.

## Files

- `src/registry.py` — `PromptVersion` (render + placeholder introspection) and `PromptRegistry`.
- `src/governance.py` — the rule set, `lint()` and `assert_compliant()`.
- `src/catalog.py` — compliant prompts registered at import time.

## Run

```bash
pip install -r requirements.txt
pytest
python -c "from src.catalog import REGISTRY; print(REGISTRY.get('support_reply').render(customer_message='Where is my refund?'))"
```

## How I'd productionize

- Store the catalog in a backing store (DB/Git) and expose **promotion workflow**
  (draft → staging → prod) with the lint as the gate.
- Tie each prompt version to its **evaluation scores** from
  [`07_eval_nondeterministic`](../07_eval_nondeterministic/) so a promotion needs both
  compliance *and* a non-regressing eval.
- Add A/B and rollback by pinning `version` per environment.
