"""Wire MCP tools into an Azure OpenAI agent.

This is the integration the JD asks for: an Azure-backed LLM consuming tools
served over MCP. The MCP server (``mcp_server.py``) is launched as a subprocess;
``langchain-mcp-adapters`` converts its MCP tools into LangChain tools, which a
LangGraph ReAct agent can call. Swapping in more MCP servers (databases, search,
internal APIs) is just adding more entries — that's the scalability point.
"""

from __future__ import annotations

import asyncio

from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .azure_llm import build_llm

# How to launch our MCP server. In production this could equally be a remote
# server over HTTP/SSE instead of a local stdio subprocess.
_SERVER = StdioServerParameters(command="python", args=["-m", "src.mcp_server"])


async def ask(question: str) -> str:
    async with stdio_client(_SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)  # MCP tools -> LangChain tools
            agent = create_react_agent(build_llm(), tools)
            result = await agent.ainvoke({"messages": [("user", question)]})
            return result["messages"][-1].content


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    answer = asyncio.run(
        ask("Convert 1000 USD to AED and tell me the cheque clearing policy.")
    )
    print(answer)
