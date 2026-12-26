from fpdf import FPDF

pdf = FPDF()
pdf.add_page()
pdf.set_font("Helvetica", "B", 16)
pdf.cell(0, 10, "SHADY SUPPLIES LLC", new_x="LMARGIN", new_y="NEXT")

pdf.set_font("Helvetica", size=11)
# Notice: NO PO number here!
pdf.cell(0, 8, "Invoice #: INV-BAD-007 | Date: 2026-12-22", new_x="LMARGIN", new_y="NEXT")
pdf.ln(6)

pdf.cell(0, 8, "Consulting Services | Qty: 2 | Unit Price: $100.00 | Amount: $200.00", new_x="LMARGIN", new_y="NEXT")
pdf.ln(6)
pdf.cell(0, 8, "Subtotal: $200.00", new_x="LMARGIN", new_y="NEXT")
pdf.cell(0, 8, "Tax (10%): $20.00", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "B", 12)
# Intentional math error ($999 instead of $220)!
pdf.cell(0, 10, "Total Due: $999.00", new_x="LMARGIN", new_y="NEXT")

pdf.output("samples/broken_invoice.pdf")
print("Created samples/broken_invoice.pdf")