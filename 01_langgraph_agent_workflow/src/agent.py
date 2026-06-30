r"""A tool-using agent built explicitly as a LangGraph ``StateGraph``.

This is the canonical agent loop written out by hand rather than via a prebuilt
helper, so the moving parts are visible:

    START -> agent -> (tool calls?) --yes--> tools -> agent ...
                                  \--no--> END

- ``agent`` node: the LLM, with tools bound, decides to answer or to call tools.
- ``tools`` node: executes whatever tool calls the LLM emitted (``ToolNode``).
- ``should_continue``: the conditional edge that closes the loop when the LLM
  stops asking for tools.

State is just the running message list; ``add_messages`` appends each turn.
"""

from __future__ import annotations

import os
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, SystemMessage
from langchain_openai import AzureChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from .tools import ALL_TOOLS

_SYSTEM = SystemMessage(
    content=(
        "You are a banking operations assistant. Use the provided tools for any "
        "rate, conversion, or policy question instead of guessing. Be concise."
    )
)


class AgentState(TypedDict):
    """Shared state flowing through the graph."""

    messages: Annotated[list[AnyMessage], add_messages]


def build_llm() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        temperature=0,
    )


def build_agent(llm: AzureChatOpenAI | None = None):
    """Compile and return the runnable agent graph."""
    llm = llm or build_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def agent_node(state: AgentState) -> dict:
        """Call the model on the conversation so far."""
        response = llm_with_tools.invoke([_SYSTEM, *state["messages"]])
        return {"messages": [response]}

    def should_continue(state: AgentState) -> str:
        """Route to the tool node if the model asked for a tool, else stop."""
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", None) else END

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")  # loop back after running tools

    return graph.compile()


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    agent = build_agent()
    result = agent.invoke(
        {"messages": [("human", "How much is 1000 USD in AED, and what's the cheque clearing rule?")]}
    )
    for message in result["messages"]:
        message.pretty_print()
