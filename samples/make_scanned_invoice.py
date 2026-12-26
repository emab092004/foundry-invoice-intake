from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fpdf import FPDF

# 1. Create a blank white image (A4-like proportions in pixels)
img = Image.new("RGB", (1000, 1200), color="white")
draw = ImageDraw.Draw(img)

# Load clean Windows Arial font (fallback to default if missing)
try:
    font_bold = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28)
    font_regular = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)
except OSError:
    font_bold = ImageFont.load_default()
    font_regular = ImageFont.load_default()

# 2. "Draw" the invoice as pixels (NOT text!) onto the image
draw.text((60, 60), "NORTHWIND HARDWARE CO.", fill="black", font=font_bold)
draw.text((60, 115), "Invoice #: INV-SCAN-7721   |   Date: 2026-12-20", fill="black", font=font_regular)
draw.text((60, 155), "PO Number: PO-9001   |   Bill To: Contoso Ltd.", fill="black", font=font_regular)

draw.line((60, 210, 920, 210), fill="black", width=2)
draw.text((60, 230), "Description                      Qty     Unit Price     Total", fill="black", font=font_bold)
draw.line((60, 270, 920, 270), fill="black", width=2)

draw.text((60, 295), "Industrial Barcode Scanner       2       $200.00      $400.00", fill="black", font=font_regular)
draw.text((60, 335), "Thermal Label Rolls (Box)        4        $25.00      $100.00", fill="black", font=font_regular)

draw.line((60, 400, 920, 400), fill="black", width=2)
draw.text((60, 430), "Subtotal: $500.00", fill="black", font=font_regular)
draw.text((60, 470), "Tax (10%): $50.00", fill="black", font=font_regular)
draw.text((60, 520), "Total Due: $550.00", fill="black", font=font_bold)

# 3. Tilt the image 1.2 degrees so it behaves like a real paper scan!
scanned_img = img.rotate(1.2, expand=False, fillcolor="white")
img_path = Path("samples/scanned_invoice.png")
scanned_img.save(img_path)

# 4. Wrap that PNG picture inside a PDF (zero selectable text inside!)
pdf = FPDF()
pdf.add_page()
pdf.image(str(img_path), x=0, y=0, w=210)
pdf_path = Path("samples/scanned_invoice.pdf")
pdf.output(str(pdf_path))

print("Created image-only scanned PDF:", pdf_path)