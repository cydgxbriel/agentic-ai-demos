"""LLM extraction step: raw document text -> typed ``InvoiceExtraction``.

Uses Azure OpenAI with LangChain's ``with_structured_output``, which constrains
the model to return JSON matching our Pydantic schema (function/tool calling
under the hood). The model can therefore only return the shape we asked for —
the first line of defence before the deterministic checks in ``validation.py``.
"""

from __future__ import annotations

import os

from langchain_openai import AzureChatOpenAI

from .schema import InvoiceExtraction

_SYSTEM_PROMPT = """You are an invoice extraction engine for an accounts-payable pipeline.
Extract the fields exactly as printed on the document. Rules:
- Never invent a value. If a field is missing or unreadable, leave optional fields
  empty and lower your overall_confidence.
- Copy numbers verbatim; do not "fix" arithmetic — downstream validation does that.
- currency must be the ISO 4217 code (e.g. AED, USD, EUR).
- overall_confidence is your honest estimate (0..1) that the whole extraction is correct.
"""


def build_llm() -> AzureChatOpenAI:
    """Construct the Azure OpenAI client from environment variables.

    Required: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_API_VERSION, AZURE_OPENAI_DEPLOYMENT.
    """
    return AzureChatOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        temperature=0,  # extraction wants determinism, not creativity
    )


def extract_invoice(document_text: str, llm: AzureChatOpenAI | None = None) -> InvoiceExtraction:
    """Extract a structured invoice from OCR/plain text.

    ``llm`` is injectable so tests can pass a fake; in production call with no
    argument and it builds the Azure client from the environment.
    """
    llm = llm or build_llm()
    structured = llm.with_structured_output(InvoiceExtraction)
    return structured.invoke(
        [
            ("system", _SYSTEM_PROMPT),
            ("human", f"Extract this document:\n\n{document_text}"),
        ]
    )


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    sample = (
        "ACME TRADING LLC\nInvoice #INV-2026-0042\nDate: 2026-03-11\n"
        "1x Consulting  AED 1000.00\n2x License   AED 250.00 = AED 500.00\n"
        "Subtotal: AED 1500.00\nVAT 5%: AED 75.00\nTotal: AED 1575.00\n"
    )
    from .validation import decide, validate_invoice

    inv = extract_invoice(sample)
    issues = validate_invoice(inv)
    print(inv.model_dump_json(indent=2))
    print("issues:", issues)
    print("decision:", decide(inv, issues))
