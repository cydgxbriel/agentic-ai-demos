# 06 · Human-in-the-Loop, Guardrails & Monitoring

> **JD responsibility:** *Implement Human-in-the-Loop (HITL), AI guardrails, and monitoring.*

An outbound action is only executed after it (1) clears **input and output guardrails** and
(2) is **approved by a human**. The pause for the human is a real LangGraph `interrupt`: the
run stops, the caller inspects the draft, then resumes the *same thread* with the decision.
Every node is wrapped in **monitoring** (structured logs + counters + timings).

## Flow

```mermaid
flowchart TD
    START([START]) --> IG[input_guardrail]
    IG -->|injection| E1([END · blocked])
    IG -->|ok| GEN[generate draft]
    GEN --> OG[output_guardrail]
    OG -->|secret / PII / advice| E2([END · blocked])
    OG -->|ok| HA[human_approval · interrupt]
    HA --> EX[execute]
    EX --> E3([END])
```

## The three pieces

| Piece | File | What it does |
|-------|------|--------------|
| **Guardrails** | `src/guardrails.py` | Deterministic input screen (prompt-injection) and output screen (leaked secrets, PII, financial advice). Pure functions, fully tested. |
| **HITL** | `src/graph.py` → `human_approval` | Real `interrupt` approval gate. The graph compiles with a checkpointer so the thread can be resumed with `Command(resume={"action": "approve"})`. |
| **Monitoring** | `src/monitoring.py` | JSON logs, counters (`blocked_input`, `human_approve`, …) and per-node latency via a `span` context manager. |

## Resume contract

```python
app, tel = build_workflow()
cfg = {"configurable": {"thread_id": "t1"}}
paused = app.invoke({"request": "..."}, cfg)      # runs until interrupt
paused["__interrupt__"][0].value                   # -> {draft, question}
app.invoke(Command(resume={"action": "approve"}), cfg)   # or "reject" / edited_text
```

## Run

```bash
pip install -r requirements.txt
pytest                 # guardrails, offline
cp .env.example .env   # add Azure creds for the full workflow
python -m src.graph    # runs to the interrupt, then auto-approves
```

## How I'd productionize

- Add **Azure AI Content Safety** as a model-based layer on top of the regex guardrails.
- Back the checkpointer with **Postgres** so approvals can wait hours/days across restarts,
  and surface the interrupt payload in a review UI (the queue that
  [`02_idp_structured_extraction`](../02_idp_structured_extraction/) routes `NEEDS_REVIEW` to).
- Emit the monitoring spans/counters to **OpenTelemetry / Azure Monitor** with the same call sites.
