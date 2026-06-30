# 04 · MCP Tools + Azure AI Integration

> **JD responsibility:** *Integrate APIs, MCP tools, and Azure AI services into scalable pipelines.*

An Azure OpenAI agent that calls tools served over the **Model Context Protocol (MCP)**.
Tools are defined once on an MCP server and consumed by an LLM client through a thin adapter —
so adding capabilities (a database, a search index, an internal API) is just registering
another MCP server, not writing more bespoke glue. That reusability is the scalability point.

> Reference implementation built to document the MCP + Azure integration pattern cleanly.

## Architecture

```mermaid
flowchart LR
    subgraph Client
      LLM[Azure OpenAI<br/>LangGraph ReAct agent]
      AD[langchain-mcp-adapters]
    end
    subgraph Server[MCP server · banking-tools]
      T1[get_exchange_rate]
      T2[search_policy]
    end
    LLM <-->|tool calls| AD
    AD <-->|MCP · stdio| Server
```

## Files

- `src/mcp_server.py` — a `FastMCP` server exposing two tools over stdio.
- `src/agent_client.py` — launches the server, loads its tools via `langchain-mcp-adapters`,
  and hands them to a LangGraph ReAct agent backed by Azure OpenAI.
- `src/azure_llm.py` — the Azure OpenAI client factory.

## Why MCP instead of hard-wired tools

| Hard-wired function tools | MCP tools |
|---------------------------|-----------|
| Bound to one app/runtime | Reusable across any MCP client (IDE, Claude Desktop, our agent) |
| Glue rewritten per integration | Register one more server entry |
| Tool + model deploy together | Tools evolve and deploy independently |

## Run

```bash
pip install -r requirements.txt
cp .env.example .env            # Azure creds for the agent
# inspect the server's tools standalone:
python -m src.mcp_server        # speaks MCP over stdio
# or run the full agent (launches the server for you):
python -m src.agent_client
```

## How I'd productionize

- Serve MCP over **HTTP/SSE** (not stdio) so servers scale and deploy independently of clients.
- Put **auth + rate limiting** at the MCP boundary; treat each server as a governed API surface.
- Add servers incrementally (Document Intelligence, AI Search, core-banking APIs) — the agent
  code doesn't change, it just sees more tools.
