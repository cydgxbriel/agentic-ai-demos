# 05 · Dual Orchestration — Orkes Conductor + LangGraph

> **JD responsibility:** *Develop orchestration workflows using Orkes Conductor + LangGraph.*

Two orchestrators, two jobs:

- **Orkes Conductor** owns the **durable business process** — sequencing, branching, retries,
  human tasks, and surviving restarts. It is the system of record for "where is this document
  in the workflow".
- **LangGraph** owns the **LLM reasoning** for a single step — the triage agent that reads a
  document and returns a decision.

A Conductor `SIMPLE` task is handled by a Python **worker** that calls the LangGraph agent.
Conductor then branches on the agent's decision: auto-post, or route to a `HUMAN` task.

> Reference implementation documenting the dual-orchestration pattern. It targets a Conductor
> server (e.g. the free [Orkes Playground](https://play.orkes.io)); no server is bundled here.

## Architecture

```mermaid
flowchart TD
    subgraph Conductor[Orkes Conductor · durable process]
      A[analyze_document<br/>SIMPLE] --> S{SWITCH on decision}
      S -->|needs_review| H[human_review<br/>HUMAN task]
      S -->|auto_post| P[auto_post<br/>SIMPLE]
    end
    subgraph Worker[Python worker]
      W[analyze_document worker]
    end
    subgraph LangGraph[LangGraph · reasoning]
      T[triage] --> D[decide]
    end
    A -. polled by .-> W
    W --> T
```

## Who owns what

| Concern | Orkes Conductor | LangGraph |
|---------|-----------------|-----------|
| Process sequencing & branching | ✅ | |
| Retries, timeouts, durability | ✅ | |
| Human tasks / approvals | ✅ (`HUMAN` task) | |
| LLM reasoning for one step | | ✅ |
| Tool calling within a step | | ✅ |

## Files

- `workflows/document_review.json` — the Conductor workflow (SIMPLE → SWITCH → HUMAN/auto_post).
- `src/worker.py` — `@worker_task` workers; `analyze_document` delegates to LangGraph.
- `src/langgraph_agent.py` — the triage agent (`triage → decide`) and its `analyze()` entry point.

## Run (against a Conductor server)

```bash
pip install -r requirements.txt
cp .env.example .env          # Orkes Playground + Azure creds
# 1) register workflows/document_review.json in the Conductor UI (or via API)
# 2) start the workers:
python -m src.worker
# 3) start a 'document_review' workflow with {"document_text": "..."} from the UI/API
```

## How I'd productionize

- Define **task & workflow versions** in code and register them in CI; pin worker→task versions.
- Set per-task **retry/timeout/rate-limit** policies in Conductor; keep workers stateless and scalable.
- Wire the `HUMAN` task to the same review queue used by
  [`06_hitl_guardrails_monitoring`](../06_hitl_guardrails_monitoring/) so HITL is consistent
  whether the pause is owned by Conductor (process) or LangGraph (in-step).
