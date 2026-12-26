import json
import os
from dotenv import load_dotenv
from openai import APIConnectionError, APITimeoutError, RateLimitError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_random_exponential
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

from app.extractor import extract_invoice
from app.schemas import InvoiceData, validate_invoice_math

load_dotenv()


def _clean_json_text(raw_output: str) -> str:
    """
    Beginner helper: sometimes an AI wraps JSON inside ```json ... ``` markdown.
    .strip() removes extra spaces/newlines around the edges so JSON parsing never breaks.
    """
    text = raw_output.strip()
    if text.startswith("```"):
        # Split into lines, drop the first ``` line and last ``` line
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


@retry(
    retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIConnectionError)),
    wait=wait_random_exponential(min=2, max=20),
    stop=stop_after_attempt(4),
    reraise=True,
)
def _call_foundry_agent(raw_text: str, prebuilt_fields: dict) -> tuple[InvoiceData, int]:
    """Send the Document Intelligence output to the Agent you manage in Foundry Portal."""
    endpoint = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
    agent_name = os.environ["AZURE_AI_AGENT_NAME"]

    # We only send the invoice data — the instructions live inside your Foundry Portal Agent!
    user_input = (
        f"=== DOCUMENT INTELLIGENCE HINTS ===\n"
        f"{json.dumps(prebuilt_fields, indent=2)}\n\n"
        f"=== FULL INVOICE TEXT ===\n"
        f"{raw_text}"
    )

    with DefaultAzureCredential() as credential:
        with AIProjectClient(endpoint=endpoint, credential=credential) as project_client:
            openai_client = project_client.get_openai_client()

            # responses.create + agent_reference invokes your Portal Agent by name!
            response = openai_client.responses.create(
                extra_body={
                    "agent_reference": {
                        "name": agent_name,
                        "type": "agent_reference",
                    }
                },
                input=user_input,
            )

    clean_json = _clean_json_text(response.output_text)

    # Pydantic validates the JSON text from the Agent against our strict InvoiceData form
    invoice = InvoiceData.model_validate_json(clean_json)
    tokens_used = response.usage.total_tokens if response.usage else 0
    return invoice, tokens_used


def process_invoice(file_bytes: bytes) -> dict:
    """
    Production Pipeline:
    1. Document Intelligence (F0 OCR) -> 2. Foundry Portal Agent (with Guardrails) -> 3. Python Math
    """
    extracted = extract_invoice(file_bytes)

    invoice, tokens_used = _call_foundry_agent(
        raw_text=extracted["raw_text"],
        prebuilt_fields=extracted["prebuilt_fields"],
    )

    validation = validate_invoice_math(invoice)
    status = "approved_ready" if validation.is_valid else "needs_review"

    return {
        "status": status,
        "invoice": invoice.model_dump(),
        "validation": validation.model_dump(),
        "tokens_used": tokens_used,
    }


if __name__ == "__main__":
    print("Calling your Foundry Portal Agent...")
    with open("samples/scanned_invoice.pdf", "rb") as f:
        result = process_invoice(f.read())

    print("=== FOUNDRY-FIRST PIPELINE RESULT ===")
    print(json.dumps(result, indent=2))