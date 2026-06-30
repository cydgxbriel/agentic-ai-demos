"""An MCP (Model Context Protocol) server exposing banking tools.

MCP is the open standard for exposing tools/data to any LLM client in a
reusable, transport-agnostic way. Defining tools here means *any* MCP-capable
client (Claude Desktop, an IDE, our own agent in ``agent_client.py``) can use
them without bespoke glue.

Run standalone:  python -m src.mcp_server   (speaks MCP over stdio)
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("banking-tools")

_RATES = {("USD", "AED"): 3.6725, ("EUR", "AED"): 3.99, ("AED", "USD"): 0.2723}
_POLICIES = {
    "transfer limit": "Daily outbound transfer limit for retail accounts is AED 50,000.",
    "cheque clearing": "Inward cheques clear T+1; amounts over AED 500,000 need dual approval.",
}


@mcp.tool()
def get_exchange_rate(base: str, quote: str) -> float:
    """Return the FX rate to convert one unit of `base` into `quote` (ISO 4217)."""
    key = (base.strip().upper(), quote.strip().upper())
    if key not in _RATES:
        raise ValueError(f"no rate for {key}")
    return _RATES[key]


@mcp.tool()
def search_policy(query: str) -> str:
    """Look up an internal banking policy by keyword."""
    q = query.lower()
    for key, value in _POLICIES.items():
        if key in q:
            return value
    return "No matching policy found."


if __name__ == "__main__":
    # stdio transport: the client launches this process and talks over stdin/stdout.
    mcp.run(transport="stdio")
