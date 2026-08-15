"""
Overlays a double-line rectangular border frame (matching the NIELIT sample's
page template) onto every page of the generated report PDF.
"""
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader, PdfWriter
import io

SRC = "/home/claude/covid_project/report_content_only.pdf"
OUT = "/home/claude/covid_project/Global_COVID19_Real_Data_Curation_Report.pdf"

reader = PdfReader(SRC)
page_w = float(reader.pages[0].mediabox.width)
page_h = float(reader.pages[0].mediabox.height)

# Build one border overlay page (outer thick rule + inner thin rule, like the sample)
buf = io.BytesIO()
c = canvas.Canvas(buf, pagesize=(page_w, page_h))
margin_outer = 14  # points from page edge
margin_inner = 18  # points from page edge (second, thinner rule)
c.setLineWidth(1.6)
c.rect(margin_outer, margin_outer, page_w - 2 * margin_outer, page_h - 2 * margin_outer)
c.setLineWidth(0.7)
c.rect(margin_inner, margin_inner, page_w - 2 * margin_inner, page_h - 2 * margin_inner)
c.save()
buf.seek(0)
border_page = PdfReader(buf).pages[0]

writer = PdfWriter()
for page in reader.pages:
    page.merge_page(border_page)
    writer.add_page(page)

with open(OUT, "wb") as f:
    writer.write(f)

print("Done. Pages:", len(reader.pages))
