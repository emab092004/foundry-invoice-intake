# Pydantic lets us define strict "forms" (models) for our data
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    """Represents ONE row in the invoice table."""
    description: str = Field(description="Item or service description")
    quantity: float = Field(description="Number of units")
    unit_price: float = Field(description="Price per single unit")
    line_total: float = Field(description="Total amount for this row")


class InvoiceData(BaseModel):
    """Represents the complete, clean invoice extracted by gpt-4.1-mini."""
    vendor_name: str = Field(description="Company issuing the invoice")
    invoice_number: str = Field(description="Unique invoice ID")
    invoice_date: str = Field(description="Invoice date in YYYY-MM-DD format")
    po_number: str | None = Field(default=None, description="Purchase Order number if present, else null")
    currency: str = Field(default="USD", description="3-letter currency code like USD, EUR, SAR")

    # list[LineItem] means a Python list containing zero or more LineItem objects
    line_items: list[LineItem] = Field(description="All itemized rows on the invoice")

    subtotal: float = Field(description="Amount before tax")
    tax_amount: float = Field(description="Total tax charged")
    total_amount: float = Field(description="Final amount due")


class ValidationReport(BaseModel):
    """Output of our Python math and business-rule checks."""
    is_valid: bool
    warnings: list[str]


def validate_invoice_math(invoice: InvoiceData) -> ValidationReport:
    """
    Pure Python check (NO AI used here!).
    Verifies line items, subtotal, tax, and missing PO numbers.
    """
    warnings: list[str] = []

    # 1. Check each row: quantity * unit_price should equal line_total
    # enumerate(..., start=1) loops through the list AND gives us a row number (1, 2, 3...)
    for idx, item in enumerate(invoice.line_items, start=1):
        expected_line = round(item.quantity * item.unit_price, 2)
        # abs(...) gets the positive difference; 0.02 allows tiny 1-2 cent rounding differences
        if abs(expected_line - item.line_total) > 0.02:
            warnings.append(
                f"Row {idx} ({item.description}): {item.quantity} x {item.unit_price} = {expected_line}, "
                f"but invoice says {item.line_total}"
            )

    # 2. Check if sum of all line_totals equals subtotal
    lines_sum = round(sum(item.line_total for item in invoice.line_items), 2)
    if invoice.line_items and abs(lines_sum - invoice.subtotal) > 0.02:
        warnings.append(f"Line items sum to {lines_sum}, but subtotal says {invoice.subtotal}")

    # 3. Check if subtotal + tax_amount equals total_amount
    expected_total = round(invoice.subtotal + invoice.tax_amount, 2)
    if abs(expected_total - invoice.total_amount) > 0.02:
        warnings.append(
            f"Subtotal ({invoice.subtotal}) + Tax ({invoice.tax_amount}) = {expected_total}, "
            f"but total says {invoice.total_amount}"
        )

    # 4. Business rule example: flag invoices without a Purchase Order
    if not invoice.po_number:
        warnings.append("Missing PO number (requires manual manager review)")

    # If warnings list is empty (len == 0), is_valid is True!
    return ValidationReport(is_valid=(len(warnings) == 0), warnings=warnings)