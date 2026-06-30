"""The prompt catalog — compliant prompts registered at import time.

This is what an application imports: ``from src.catalog import REGISTRY`` and
then ``REGISTRY.get("support_reply").render(...)``. Every prompt here has passed
governance, because ``register`` enforces it.
"""

from __future__ import annotations

from .registry import PromptRegistry, PromptVersion

REGISTRY = PromptRegistry()

REGISTRY.register(
    PromptVersion(
        name="support_reply",
        version="1.0.0",
        owner="cyd.goncalves",
        tags=("support", "customer-facing"),
        required_vars=("customer_message",),
        template=(
            "You are a bank support agent. Answer the customer briefly and politely.\n"
            "Only use information from the bank's official policies; if you don't know, "
            "say you'll escalate. Do not give financial advice.\n\n"
            "Customer: {customer_message}"
        ),
    )
)

REGISTRY.register(
    PromptVersion(
        name="doc_extraction",
        version="1.0.0",
        owner="cyd.goncalves",
        tags=("idp", "extraction"),
        required_vars=("document_text",),
        template=(
            "Extract the invoice fields as printed. Do not invent values; if a field is "
            "missing, leave it empty and lower your confidence.\n\n"
            "Document:\n{document_text}"
        ),
    )
)
