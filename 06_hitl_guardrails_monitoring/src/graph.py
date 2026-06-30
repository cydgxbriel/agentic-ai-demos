"""A human-in-the-loop workflow with guardrails and monitoring.

An outbound action (here: a customer-facing reply that may move money) is only
executed after it clears output guardrails AND a human approves it. The pause
for the human is a real LangGraph ``interrupt`` — the run stops, the caller
inspects the draft, then resumes the *same thread* with the decision.

    START -> input_guardrail --blocked--> END
                |
              generate -> output_guardrail --blocked--> END
                                  |
                           human_approval (interrupt) -> execute -> END
"""

from __future__ import annotations

import os
from typing import Literal, TypedDict

from langchain_openai import AzureChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .guardrails import check_input, check_output
from .monitoring import Telemetry

_SYSTEM = (
    "You are a bank support agent. Draft a short, professional reply. "
    "Never promise returns or give investment advice; never include secrets or PII."
)


class State(TypedDict, total=False):
    request: str
    draft: str
    status: str
    violations: list[str]
    approval: dict
    result: str


def build_workflow(llm: AzureChatOpenAI | None = None, telemetry: Telemetry | None = None):
    """Compile the HITL workflow. Requires a checkpointer so ``interrupt`` can resume."""
    tel = telemetry or Telemetry()

    def _llm() -> AzureChatOpenAI:
        return llm or AzureChatOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
            azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
            temperature=0.2,
        )

    def input_guardrail(state: State) -> dict:
        with tel.span("input_guardrail"):
            result = check_input(state["request"])
            if not result.allowed:
                tel.incr("blocked_input")
                tel.log("guardrail.block", stage="input", reason=result.reason)
                return {"status": "blocked_input", "violations": result.violations}
            return {"status": "input_ok"}

    def generate(state: State) -> dict:
        with tel.span("generate"):
            response = _llm().invoke([("system", _SYSTEM), ("human", state["request"])])
            return {"draft": response.content}

    def output_guardrail(state: State) -> dict:
        with tel.span("output_guardrail"):
            result = check_output(state["draft"])
            if not result.allowed:
                tel.incr("blocked_output")
                tel.log("guardrail.block", stage="output", reason=result.reason)
                return {"status": "blocked_output", "violations": result.violations}
            return {"status": "awaiting_approval"}

    def human_approval(state: State) -> dict:
        # Execution pauses here. The caller resumes with Command(resume={...}).
        decision = interrupt(
            {"draft": state["draft"], "question": "Approve, edit or reject this reply?"}
        )
        tel.incr(f"human_{decision.get('action', 'unknown')}")
        return {"approval": decision}

    def execute(state: State) -> dict:
        approval = state.get("approval", {})
        if approval.get("action") == "approve":
            final = approval.get("edited_text") or state["draft"]
            tel.log("action.executed", chars=len(final))
            return {"status": "executed", "result": final}
        tel.log("action.rejected", reason=approval.get("reason", ""))
        return {"status": "rejected", "result": ""}

    def after_input(state: State) -> Literal["generate", "__end__"]:
        return "generate" if state["status"] == "input_ok" else END

    def after_output(state: State) -> Literal["human_approval", "__end__"]:
        return "human_approval" if state["status"] == "awaiting_approval" else END

    graph = StateGraph(State)
    graph.add_node("input_guardrail", input_guardrail)
    graph.add_node("generate", generate)
    graph.add_node("output_guardrail", output_guardrail)
    graph.add_node("human_approval", human_approval)
    graph.add_node("execute", execute)

    graph.add_edge(START, "input_guardrail")
    graph.add_conditional_edges("input_guardrail", after_input)
    graph.add_edge("generate", "output_guardrail")
    graph.add_conditional_edges("output_guardrail", after_output)
    graph.add_edge("human_approval", "execute")
    graph.add_edge("execute", END)

    # A checkpointer is mandatory for interrupt/resume to work.
    return graph.compile(checkpointer=MemorySaver()), tel


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    app, tel = build_workflow()
    config = {"configurable": {"thread_id": "demo-1"}}

    # 1) Run until the interrupt.
    paused = app.invoke({"request": "Can I get a refund on the duplicate charge?"}, config)
    print("interrupt payload:", paused["__interrupt__"][0].value)

    # 2) A human approves; resume the same thread.
    done = app.invoke(Command(resume={"action": "approve"}), config)
    print("final status:", done["status"])
    print("telemetry:", tel.snapshot())
