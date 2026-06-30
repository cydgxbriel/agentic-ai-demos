"""The reasoning layer: a small LangGraph agent that triages a document.

In the dual-orchestration split, **LangGraph owns the LLM reasoning** for a single
step, while **Orkes Conductor owns the durable business process** that calls this
step (see ``worker.py`` and ``workflows/document_review.json``).

``analyze`` is the plain-Python entry point the Conductor worker calls; it returns
a JSON-serializable dict, which is exactly what a Conductor task hands back.
"""

from __future__ import annotations

import os
from typing import Literal, TypedDict

from langchain_openai import AzureChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


class Triage(BaseModel):
    risk: Literal["low", "medium", "high"] = Field(..., description="Risk of the document.")
    summary: str = Field(..., description="One-line summary.")


class State(TypedDict, total=False):
    document_text: str
    risk: str
    summary: str
    decision: str


def _llm() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        temperature=0,
    )


def build_graph(llm: AzureChatOpenAI | None = None):
    model = llm or _llm()

    def triage(state: State) -> dict:
        result: Triage = model.with_structured_output(Triage).invoke(
            [
                ("system", "Triage this document. Classify its risk and summarize in one line."),
                ("human", state["document_text"]),
            ]
        )
        return {"risk": result.risk, "summary": result.summary}

    def decide(state: State) -> dict:
        # High/medium risk -> a human must review; low risk -> straight-through.
        decision = "needs_review" if state["risk"] in ("high", "medium") else "auto_post"
        return {"decision": decision}

    graph = StateGraph(State)
    graph.add_node("triage", triage)
    graph.add_node("decide", decide)
    graph.add_edge(START, "triage")
    graph.add_edge("triage", "decide")
    graph.add_edge("decide", END)
    return graph.compile()


def analyze(document_text: str) -> dict:
    """Run the agent and return a Conductor-friendly dict: {decision, risk, summary}."""
    final = build_graph().invoke({"document_text": document_text})
    return {"decision": final["decision"], "risk": final["risk"], "summary": final["summary"]}
