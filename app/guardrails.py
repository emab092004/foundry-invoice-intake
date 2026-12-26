import os
from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.ai.contentsafety import ContentSafetyClient
from azure.ai.contentsafety.models import AnalyzeTextOptions

load_dotenv()


def check_text_safety(text: str, max_severity: int = 2) -> dict:
    """
    Checks text using Azure AI Content Safety (F0 free tier).
    Severity goes from 0 (safe) to 6 (high risk). We block anything > max_severity.
    """
    endpoint = os.environ["CONTENT_SAFETY_ENDPOINT"]
    key = os.environ["CONTENT_SAFETY_KEY"]

    client = ContentSafetyClient(endpoint, AzureKeyCredential(key))

    # [:1000] is Python "slicing" — it takes only the first 1,000 characters.
    # Why? Content Safety F0 counts 1 record per 1,000 chars (5,000/month limit).
    sample_text = text[:1000] if text else "empty"

    request = AnalyzeTextOptions(text=sample_text)
    response = client.analyze_text(request)

    # Build a simple Python dictionary {category_name: severity_score}
    scores = {}
    flagged = False

    for item in response.categories_analysis:
        severity = item.severity or 0
        scores[str(item.category)] = severity
        if severity > max_severity:
            flagged = True

    return {
        "is_safe": not flagged,
        "scores": scores,
    }


# This block ONLY runs when you execute this file directly (not when imported by other files)
if __name__ == "__main__":
    from app.schemas import LineItem, InvoiceData, validate_invoice_math

    # Test 1: Check Azure Content Safety on clean sample text
    safety = check_text_safety("Invoice #101 from ACME Supplies for server cables.")
    print("Safety check:", safety)

    # Test 2: Test our math validator with an intentional error ($999 instead of $682)
    fake_invoice = InvoiceData(
        vendor_name="ACME",
        invoice_number="INV-1",
        invoice_date="2026-12-24",
        line_items=[LineItem(description="Cables", quantity=2, unit_price=100.0, line_total=200.0)],
        subtotal=200.0,
        tax_amount=20.0,
        total_amount=999.0,  # Intentional mistake!
    )
    report = validate_invoice_math(fake_invoice)
    print("Math validation:", report.model_dump())