from app.db import compute_file_hash
from app.schemas import InvoiceData, LineItem, validate_invoice_math


def test_valid_invoice_passes():
    inv = InvoiceData(
        vendor_name="ACME",
        invoice_number="INV-1",
        invoice_date="2026-12-20",
        po_number="PO-100",
        line_items=[LineItem(description="Cable", quantity=2, unit_price=50.0, line_total=100.0)],
        subtotal=100.0,
        tax_amount=10.0,
        total_amount=110.0,
    )
    report = validate_invoice_math(inv)
    assert report.is_valid is True
    assert report.warnings == []


def test_broken_math_and_missing_po_flagged():
    inv = InvoiceData(
        vendor_name="SHADY LLC",
        invoice_number="INV-BAD",
        invoice_date="2026-12-22",
        po_number=None,
        line_items=[LineItem(description="Service", quantity=2, unit_price=100.0, line_total=200.0)],
        subtotal=200.0,
        tax_amount=20.0,
        total_amount=999.0,
    )
    report = validate_invoice_math(inv)
    assert report.is_valid is False
    assert len(report.warnings) == 2


def test_duplicate_hash_matches():
    assert compute_file_hash(b"same-pdf") == compute_file_hash(b"same-pdf")
    assert compute_file_hash(b"pdf-a") != compute_file_hash(b"pdf-b")