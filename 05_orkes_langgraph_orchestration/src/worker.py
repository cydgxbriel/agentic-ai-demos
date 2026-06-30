"""Conductor workers — the bridge between Orkes and LangGraph.

Each ``@worker_task`` polls Orkes Conductor for work of a given task type, runs
plain Python, and returns a result. ``analyze_document`` delegates to the
LangGraph agent; ``auto_post`` is a trivial system task. The Conductor server
decides *when* each runs based on ``workflows/document_review.json``.

Run the workers (they connect out to your Conductor/Orkes server):
    python -m src.worker
"""

from __future__ import annotations

from conductor.client.automator.task_handler import TaskHandler
from conductor.client.configuration.configuration import Configuration
from conductor.client.worker.worker_task import worker_task

from .langgraph_agent import analyze


@worker_task(task_definition_name="analyze_document")
def analyze_document(document_text: str) -> dict:
    """Orkes SIMPLE task -> runs the LangGraph triage agent."""
    return analyze(document_text)


@worker_task(task_definition_name="auto_post")
def auto_post(summary: str) -> dict:
    """Low-risk straight-through posting (stubbed)."""
    return {"status": "posted", "summary": summary}


def main() -> None:
    # Configuration reads CONDUCTOR_SERVER_URL (+ auth keys for Orkes) from the env.
    config = Configuration()
    with TaskHandler(configuration=config) as handler:
        handler.start_processes()
        handler.join_processes()


if __name__ == "__main__":  # pragma: no cover - needs a running Conductor server
    main()
