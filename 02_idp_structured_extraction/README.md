# 02 · IDP — Structured Extraction with Validation

> **JD responsibility:** *Build LLM-based document processing pipelines with structured
> outputs and validation.*

Intelligent Document Processing where the model is treated as an *untrusted* extractor.
It returns a strictly-typed object, and a **deterministic validation layer** decides whether
the document can be posted automatically (straight-through) or must go to a human.

This is the core IDP pattern behind use cases like cheque clearing, invoice/AP automation
and KYC: extract → type-check → reconcile → confidence-gate → route.

## Flow

```mermaid
flowchart LR
    A[Raw OCR / document text] --> B[LLM extraction<br/>with_structured_output]
    B --> C[Pydantic schema<br/>shape + field validators]
    C --> D[Business validation<br/>arithmetic reconciliation]
    D --> E{decide}
    E -->|clean + high confidence| F[AUTO_APPROVE<br/>straight-through]
    E -->|error or low confidence| G[NEEDS_REVIEW<br/>human-in-the-loop]
    E -->|structurally broken| H[REJECT]
```

## Why two layers

| Layer | File | Guarantees |
|-------|------|------------|
| **Shape** | `src/schema.py` | The output is always the right type; currency is ISO 4217; required fields are non-blank. |
| **Trust** | `src/validation.py` | The *numbers actually reconcile* (line items → subtotal → total) and confidence clears a threshold before anything is auto-posted. |

The model's own `overall_confidence` is never trusted on its own — it only matters **after**
the arithmetic checks pass. A confident model that returns numbers which don't add up is still
sent to review.

## Files

- `src/schema.py` — `InvoiceExtraction` / `LineItem` Pydantic models (the contract).
- `src/extractor.py` — Azure OpenAI + `with_structured_output` extraction step.
- `src/validation.py` — pure-function reconciliation + `decide()` routing.
- `tests/test_validation.py` — offline tests for the deterministic core.

## Run

```bash
pip install -r requirements.txt
pytest                       # deterministic core, no API key
cp .env.example .env         # then add Azure creds for the live extractor
python -m src.extractor      # smoke test against a sample document
```

## How I'd productionize

- Replace plain-text input with **Azure Document Intelligence** layout/OCR output and feed
  the model the structured tokens + bounding boxes (so confidence can be field-level).
- Persist every decision (input hash, extraction, issues, decision) for audit and to build an
  evaluation set — see [`07_eval_nondeterministic`](../07_eval_nondeterministic/).
- Send `NEEDS_REVIEW` items to the approval queue in
  [`06_hitl_guardrails_monitoring`](../06_hitl_guardrails_monitoring/).
