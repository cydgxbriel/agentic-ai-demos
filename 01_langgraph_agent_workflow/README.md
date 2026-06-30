# 01 · LangGraph Agent Workflow

> **JD responsibility:** *Design and develop agentic AI workflows using LangGraph.*

The canonical tool-using agent loop written out explicitly as a `StateGraph` — not via a
prebuilt one-liner — so every moving part is visible: the state, the model node, the tool
node, and the conditional edge that closes the loop.

## The graph

```mermaid
flowchart TD
    START([START]) --> agent[agent node<br/>LLM + bound tools]
    agent -->|has tool_calls| tools[tools node<br/>ToolNode]
    agent -->|no tool_calls| END([END])
    tools --> agent
```

1. **`agent`** — the LLM with tools bound decides whether to answer directly or call tools.
2. **`should_continue`** — conditional edge: if the last message has `tool_calls`, go to `tools`;
   otherwise finish.
3. **`tools`** — `ToolNode` runs the requested tools and appends the results.
4. The edge `tools → agent` loops back so the model can read the tool output and continue.

State is a single message list reduced with `add_messages`, so each node just returns the
messages it wants to append.

## Files

- `src/agent.py` — state definition + graph construction (`build_agent`).
- `src/tools.py` — three deterministic tools (`get_exchange_rate`, `convert_currency`,
  `search_policy`) so the only non-deterministic part is the model.

## Run

```bash
pip install -r requirements.txt
cp .env.example .env   # add Azure OpenAI creds
python -m src.agent
```

Example: *"How much is 1000 USD in AED, and what's the cheque clearing rule?"* drives the model
to call `convert_currency` and `search_policy`, then summarize.

## How I'd productionize

- Add a **checkpointer** (`MemorySaver` → Postgres) for durable, resumable threads.
- Wrap tools that touch real systems with timeouts, retries and typed errors.
- For approval-gated steps and observability, compose with
  [`06_hitl_guardrails_monitoring`](../06_hitl_guardrails_monitoring/); for running this agent
  as one step of a larger business process, see
  [`05_orkes_langgraph_orchestration`](../05_orkes_langgraph_orchestration/).
