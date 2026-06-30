"""LLM-as-judge for faithfulness / groundedness.

Used when there is no single golden string — e.g. free-form RAG answers. We ask
a separate model to score whether the answer is *supported by the provided
context*. Because the judge is itself non-deterministic, we run it at
temperature 0 and (in the runner) average several calls.
"""

from __future__ import annotations

import os

from langchain_openai import AzureChatOpenAI
from pydantic import BaseModel, Field

_JUDGE_SYSTEM = """You are a strict evaluation judge. Given a CONTEXT and an ANSWER,
decide whether every claim in the ANSWER is supported by the CONTEXT.
Do not use outside knowledge. Score groundedness from 0 (unsupported/hallucinated)
to 1 (fully supported)."""


class Verdict(BaseModel):
    faithful: bool = Field(..., description="True if no claim contradicts or exceeds the context.")
    groundedness: float = Field(..., ge=0.0, le=1.0, description="0..1 support score.")
    reasoning: str = Field(..., description="Brief justification.")


def build_judge() -> AzureChatOpenAI:
    return AzureChatOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        temperature=0,
    )


def judge_faithfulness(answer: str, context: str, judge: AzureChatOpenAI | None = None) -> Verdict:
    judge = judge or build_judge()
    structured = judge.with_structured_output(Verdict)
    return structured.invoke(
        [
            ("system", _JUDGE_SYSTEM),
            ("human", f"CONTEXT:\n{context}\n\nANSWER:\n{answer}"),
        ]
    )
