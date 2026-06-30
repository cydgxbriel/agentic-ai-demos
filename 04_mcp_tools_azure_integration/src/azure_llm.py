"""Azure OpenAI client factory — the 'Azure AI services' half of this demo."""

from __future__ import annotations

import os

from langchain_openai import AzureChatOpenAI


def build_llm(temperature: float = 0.0) -> AzureChatOpenAI:
    """Build an Azure OpenAI chat client from environment variables.

    Required: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_API_VERSION, AZURE_OPENAI_DEPLOYMENT.
    """
    return AzureChatOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        temperature=temperature,
    )
