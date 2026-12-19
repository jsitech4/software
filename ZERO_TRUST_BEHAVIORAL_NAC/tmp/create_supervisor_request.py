from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUTPUT = Path("docs/Supervisor_Research_Approval_Request.docx")


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_cell_border(cell, color: str = "D9D9D9") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge_name in ("top", "left", "bottom", "right"):
        edge = borders.find(qn(f"w:{edge_name}"))
        if edge is None:
            edge = OxmlElement(f"w:{edge_name}")
            borders.append(edge)
        edge.set(qn("w:val"), "single")
        edge.set(qn("w:sz"), "4")
        edge.set(qn("w:color"), color)


def set_font(run, size=11, bold=False):
    run.font.name = "Aptos"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)


def add_body(document: Document, text: str, after=6):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.08
    set_font(paragraph.add_run(text))
    return paragraph


def add_bullet(document: Document, label: str, text: str):
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.line_spacing = 1.05
    set_font(paragraph.add_run(label), bold=True)
    set_font(paragraph.add_run(text))
    return paragraph


def main() -> None:
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Aptos"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
    normal.font.size = Pt(11)

    title = styles["Title"]
    title.font.name = "Aptos Display"
    title._element.rPr.rFonts.set(qn("w:ascii"), "Aptos Display")
    title._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos Display")
    title.font.size = Pt(18)
    title.font.bold = True
    title.font.color.rgb = RGBColor(0, 0, 0)

    heading = styles["Heading 1"]
    heading.font.name = "Aptos"
    heading._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
    heading._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
    heading.font.size = Pt(12)
    heading.font.bold = True
    heading.font.color.rgb = RGBColor(0, 0, 0)
    heading.paragraph_format.space_before = Pt(9)
    heading.paragraph_format.space_after = Pt(4)

    document.core_properties.title = "Request for Approval to Conduct Controlled Research Study"
    document.core_properties.author = ""
    document.core_properties.subject = "Request for supervisor approval of a controlled MSc research study"
    document.core_properties.comments = ""

    p = document.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(6)
    p.add_run("Request for Approval to Conduct Controlled Research Study")

    project = document.add_paragraph()
    project.paragraph_format.space_after = Pt(12)
    set_font(project.add_run("Project: "), bold=True)
    set_font(project.add_run("Development of a Zero Trust Network Access Control System Using Machine Learning Based Behavioral Authentication"))

    metadata = document.add_table(rows=3, cols=2)
    metadata.autofit = False
    metadata.columns[0].width = Inches(1.25)
    metadata.columns[1].width = Inches(5.85)
    entries = [
        ("Date", "17 November 2026"),
        ("To", "[Supervisor Name]\\n[Department and Institution]"),
        ("From", "[Your Full Name]\\n[Programme and Matriculation Number]"),
    ]
    for row, (label, value) in zip(metadata.rows, entries):
        row.cells[0].width = Inches(1.25)
        row.cells[1].width = Inches(5.85)
        set_cell_shading(row.cells[0], "EAF1F8")
        for cell in row.cells:
            set_cell_border(cell)
            cell.vertical_alignment = 1
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
        set_font(row.cells[0].paragraphs[0].add_run(label), bold=True)
        value_paragraph = row.cells[1].paragraphs[0]
        for i, line in enumerate(value.split("\\n")):
            if i:
                value_paragraph.add_run().add_break()
            set_font(value_paragraph.add_run(line))

    add_body(document, "Dear [Supervisor Name],", after=8)
    add_body(
        document,
        "I respectfully request your approval to conduct the controlled research study described below as part of my MSc project. The study will evaluate a prototype that applies zero trust access control and behavioral authentication to a protected demonstration resource.",
    )
    add_body(
        document,
        "I will not begin real participant recruitment, collection of research data, or model training until the required institutional approval and participant-consent materials are confirmed.",
    )

    document.add_paragraph("Study scope and safeguards", style="Heading 1")
    add_bullet(document, "Participants: ", "Five consenting adults will be recruited. Each participant will complete approximately six to eight sessions across multiple days, with each session lasting about 10 to 15 minutes.")
    add_bullet(document, "Collection boundary: ", "The portal collects approved aggregate numeric behavioral features only during the project task. It does not collect typed text, passwords, OTP values, raw keystrokes, screenshots, browsing history, or activity outside the participant portal.")
    add_bullet(document, "Privacy and access: ", "Study records will use pseudonymous participant identifiers. Access will be limited to the approved researcher and supervisor or other authorized reviewers. Research exports will be minimized and will not include unnecessary identity information.")
    add_bullet(document, "Voluntary participation: ", "Participation is voluntary. Participants will receive an information sheet and provide informed consent before collection. They may withdraw at any time; withdrawal stops further collection and triggers the documented retention or deletion review process.")
    add_bullet(document, "Controlled evaluation: ", "If impostor-detection metrics are evaluated, the exercise will be supervised and limited to designated sandbox accounts. No participant will share, disclose, or use another person's real password or account.")

    document.add_paragraph("Requested approval", style="Heading 1")
    add_body(
        document,
        "I request your approval to submit or proceed with the applicable departmental or institutional ethics process and, once approved, to recruit consenting participants and conduct the study under the safeguards above. I will provide the participant information sheet, consent form, data-management plan, and final protocol in the format required by the institution.",
    )
    add_body(
        document,
        "Thank you for considering this request. I would appreciate any guidance on the required approval pathway, revisions to the protocol, and the documentation needed before recruitment begins.",
        after=12,
    )

    closing = document.add_paragraph()
    closing.paragraph_format.space_after = Pt(0)
    set_font(closing.add_run("Yours sincerely,"))
    signature = document.add_paragraph()
    signature.paragraph_format.space_before = Pt(18)
    signature.paragraph_format.space_after = Pt(0)
    set_font(signature.add_run("[Your Full Name]"), bold=True)
    details = document.add_paragraph()
    details.paragraph_format.space_after = Pt(0)
    set_font(details.add_run("[Programme and Department]\\n[University]\\n[Institutional Email Address]"), size=10)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
