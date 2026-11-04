"""Render a PDF to QA PNG pages and contact sheets using pypdfium2."""
from pathlib import Path
import shutil

import pypdfium2 as pdfium
from PIL import Image, ImageDraw


root = Path(__file__).resolve().parents[1]
pdf_path = root / "FINAL_MENG_RESEARCH_REPORT" / "COMPLETE_MENG_PROJECT_REPORT.pdf"
out = root / "tmp" / "meng_report_pdf_qa"
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
pdf = pdfium.PdfDocument(pdf_path)
pages = []
for index in range(len(pdf)):
    image = pdf[index].render(scale=1.0).to_pil().convert("RGB")
    path = out / f"page-{index + 1:03d}.png"
    image.save(path)
    pages.append(image)

for start in range(0, len(pages), 4):
    batch = pages[start:start + 4]
    thumbs = []
    for offset, image in enumerate(batch):
        thumb = image.copy()
        thumb.thumbnail((600, 850))
        canvas = Image.new("RGB", (620, 885), "white")
        canvas.paste(thumb, ((620 - thumb.width) // 2, 25))
        draw = ImageDraw.Draw(canvas)
        draw.text((15, 5), f"PDF page {start + offset + 1}", fill="black")
        thumbs.append(canvas)
    sheet = Image.new("RGB", (1240, 1770), "#dddddd")
    for offset, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((offset % 2) * 620, (offset // 2) * 885))
    sheet.save(out / f"contact-{start // 4 + 1:03d}.png")
print(f"Rendered {len(pages)} pages to {out}")
