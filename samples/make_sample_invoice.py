from fpdf import FPDF

pdf = FPDF()
pdf.add_page()
pdf.set_font("Helvetica", "B", 16)
pdf.cell(0, 10, "ACME CLOUD SUPPLIES LTD.", new_x="LMARGIN", new_y="NEXT")

pdf.set_font("Helvetica", size=11)
pdf.cell(0, 8, "Invoice #: INV-2026-0419 | Date: 2026-12-15 | PO: PO-8841", new_x="LMARGIN", new_y="NEXT")
pdf.cell(0, 8, "Bill To: Contoso Operations", new_x="LMARGIN", new_y="NEXT")
pdf.ln(6)

lines = [
    ("Server Rack Mounting Kit", "2", "$150.00", "$300.00"),
    ("Cat6A Patch Cables (20-pack)", "5", "$40.00", "$200.00"),
    ("On-site Setup Fee", "1", "$120.00", "$120.00"),
]

pdf.set_font("Helvetica", "B", 11)
pdf.cell(85, 8, "Description", border=1)
pdf.cell(25, 8, "Qty", border=1)
pdf.cell(35, 8, "Unit Price", border=1)
pdf.cell(35, 8, "Amount", border=1, new_x="LMARGIN", new_y="NEXT")

pdf.set_font("Helvetica", size=11)
for desc, qty, price, total in lines:
    pdf.cell(85, 8, desc, border=1)
    pdf.cell(25, 8, qty, border=1)
    pdf.cell(35, 8, price, border=1)
    pdf.cell(35, 8, total, border=1, new_x="LMARGIN", new_y="NEXT")

pdf.ln(6)
pdf.cell(0, 8, "Subtotal: $620.00", new_x="LMARGIN", new_y="NEXT")
pdf.cell(0, 8, "Tax (10%): $62.00", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "B", 12)
pdf.cell(0, 10, "Total Due: $682.00", new_x="LMARGIN", new_y="NEXT")

pdf.output("samples/sample_invoice.pdf")
print("Created samples/sample_invoice.pdf")