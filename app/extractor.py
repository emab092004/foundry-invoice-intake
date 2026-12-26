import os
from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest

load_dotenv()


def _read_currency(field) -> dict | None:
    if not field or not field.value_currency:
        return None
    return {
        "amount": field.value_currency.amount,
        "currency_code": field.value_currency.currency_code,
        "currency_symbol": field.value_currency.currency_symbol,
        "confidence": field.confidence,
    }


def extract_invoice(file_bytes: bytes) -> dict:
    """Send raw PDF/image bytes to Azure Document Intelligence prebuilt-invoice."""
    endpoint = os.environ["DOC_INTEL_ENDPOINT"]
    key = os.environ["DOC_INTEL_KEY"]

    client = DocumentIntelligenceClient(
        endpoint=endpoint,
        credential=AzureKeyCredential(key),
    )

    poller = client.begin_analyze_document(
        model_id="prebuilt-invoice",
        body=AnalyzeDocumentRequest(bytes_source=file_bytes),
    )
    result = poller.result()

    fields_summary = {}
    if result.documents:
        doc = result.documents[0].fields or {}
        for name in ("VendorName", "InvoiceId", "PurchaseOrder"):
            f = doc.get(name)
            if f:
                fields_summary[name] = {
                    "value": f.value_string or f.content,
                    "confidence": f.confidence,
                }
        for name in ("InvoiceDate", "DueDate"):
            f = doc.get(name)
            if f and f.value_date:
                fields_summary[name] = {
                    "value": str(f.value_date),
                    "confidence": f.confidence,
                }
        for name in ("SubTotal", "TotalTax", "InvoiceTotal"):
            c = _read_currency(doc.get(name))
            if c:
                fields_summary[name] = c

    return {
        "raw_text": result.content or "",
        "prebuilt_fields": fields_summary,
    }


if __name__ == "__main__":
    import json

    with open("samples/sample_invoice.pdf", "rb") as f:
        output = extract_invoice(f.read())

    print("=== PREBUILT FIELDS ===")
    print(json.dumps(output["prebuilt_fields"], indent=2))
    print("\n=== RAW TEXT PREVIEW ===")
    print(output["raw_text"][:400])