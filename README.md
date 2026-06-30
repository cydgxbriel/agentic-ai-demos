# Agentic AI Engineering — Reference Demos

A set of **seven small, self-contained reference implementations** for the patterns that
production agentic-AI systems are built from: LangGraph workflows, LLM document processing
with structured outputs, prompt governance, MCP + Azure tool integration, dual orchestration
with Orkes Conductor, human-in-the-loop with guardrails and monitoring, and evaluation of
non-deterministic outputs.

Each folder is **independent** and optimized for *reading*: clear, commented, idiomatic Python,
a focused `README` with a diagram, and a short note on how I would take it to production.
The code targets **Azure OpenAI** as the primary model provider.

> These are concise, didactic references — not a framework and not a product. Some demos
> (Orkes, MCP, evaluation) are reference patterns I built to study and document the approach;
> where that's the case the folder README says so explicitly.

---

## The seven demos

| # | Folder | Pattern | Key libraries |
|---|--------|---------|---------------|
| 1 | [`01_langgraph_agent_workflow`](01_langgraph_agent_workflow/) | Agentic workflow as a `StateGraph` — nodes, conditional routing, tool calling | `langgraph`, `langchain-openai` |
| 2 | [`02_idp_structured_extraction`](02_idp_structured_extraction/) | Intelligent Document Processing → typed **Pydantic** output + validation & confidence gating | `pydantic`, `langchain-openai` |
| 3 | [`03_prompt_engineering_governance`](03_prompt_engineering_governance/) | Versioned prompt registry + a governance / policy-lint layer | `pydantic` |
| 4 | [`04_mcp_tools_azure_integration`](04_mcp_tools_azure_integration/) | An **MCP** server exposing tools + a client/agent + Azure OpenAI wrapper | `mcp`, `langchain-openai` |
| 5 | [`05_orkes_langgraph_orchestration`](05_orkes_langgraph_orchestration/) | **Dual orchestration**: Orkes Conductor workflow + a worker that runs a LangGraph agent | `conductor-python`, `langgraph` |
| 6 | [`06_hitl_guardrails_monitoring`](06_hitl_guardrails_monitoring/) | **Human-in-the-loop** approval gate (`interrupt`) + input/output guardrails + structured monitoring | `langgraph` |
| 7 | [`07_eval_nondeterministic`](07_eval_nondeterministic/) | Evaluating non-deterministic LLM output — dataset, metrics, LLM-as-judge, variance | `pydantic` |

### How they map to a job description

These were written against a real "AI Engineer — Agentic AI & IDP" responsibility list:

- *Design and develop agentic AI workflows using LangGraph* → **01**
- *Build LLM-based document pipelines with structured outputs and validation* → **02**
- *Implement prompt engineering and governance frameworks* → **03**
- *Integrate APIs, MCP tools, and Azure AI services* → **04**
- *Develop orchestration workflows using Orkes Conductor + LangGraph* → **05**
- *Implement HITL, AI guardrails, and monitoring* → **06**
- *Model evaluation, testing, and debugging of non-deterministic outputs* → **07**

---

## Conventions

- **Python 3.11+**. Each demo declares its own minimal `requirements.txt`.
- **Provider config via environment** — copy `.env.example` where present. The Azure variables
  are `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`,
  `AZURE_OPENAI_DEPLOYMENT`.
- Logic that does **not** need a live model (validation, guardrail rules, metrics) ships with
  small `pytest` tests so the deterministic core is verifiable offline.
- Diagrams are inline **Mermaid** so they render directly on GitHub.

## Running a demo

```bash
cd 02_idp_structured_extraction
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest            # deterministic parts, no API key needed
# see the folder README for the live-model entry point
```

## Author

**Cyd Gonçalves** — AI Engineer, LLM & multi-agent systems on Azure.
Licensed under [MIT](LICENSE).
