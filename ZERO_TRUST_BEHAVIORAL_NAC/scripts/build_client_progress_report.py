"""Build a concise, client-ready project progress report."""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "deliverables" / "Zero_Trust_NAC_Client_Progress_Report.docx"

NAVY = "17365D"
MID_BLUE = "D9EAF7"
PALE_BLUE = "F4F8FC"
GRID = "D9D9D9"


def set_cell_shading(cell, fill):
    props = cell._tc.get_or_add_tcPr()
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), fill)
    props.append(shade)


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_border(cell, color=GRID, size="6"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = qn(f"w:{edge}")
        element = borders.find(tag)
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:color"), color)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:tblHeader")
    marker.set(qn("w:val"), "true")
    tr_pr.append(marker)


def keep_with_next(paragraph):
    paragraph.paragraph_format.keep_with_next = True


def add_text(paragraph, text, bold=False, italic=False, size=None, color=None):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    return run


def add_heading(doc, text, level=1):
    paragraph = doc.add_paragraph(style=f"Heading {level}")
    add_text(paragraph, text)
    keep_with_next(paragraph)
    return paragraph


def add_body(doc, text, lead=None):
    paragraph = doc.add_paragraph(style="Body Text")
    if lead:
        add_text(paragraph, lead, bold=True)
    add_text(paragraph, text)
    return paragraph


def add_bullets(doc, items):
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        add_text(paragraph, item)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.autofit = False
    table.style = "Table Grid"
    header_cells = table.rows[0].cells
    for idx, label in enumerate(headers):
        header_cells[idx].width = Inches(widths[idx])
        set_cell_shading(header_cells[idx], NAVY)
        set_cell_border(header_cells[idx])
        set_cell_margins(header_cells[idx])
        header_cells[idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        para = header_cells[idx].paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        add_text(para, label, bold=True, size=9, color="FFFFFF")
    set_repeat_table_header(table.rows[0])
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].width = Inches(widths[idx])
            set_cell_border(cells[idx])
            set_cell_margins(cells[idx])
            cells[idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if row_index % 2 == 1:
                set_cell_shading(cells[idx], PALE_BLUE)
            para = cells[idx].paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            add_text(para, value, size=9)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def configure_document(doc):
    section = doc.sections[0]
    section.top_margin = Inches(0.82)
    section.bottom_margin = Inches(0.78)
    section.left_margin = Inches(0.86)
    section.right_margin = Inches(0.86)
    section.header_distance = Inches(0.3)
    section.footer_distance = Inches(0.3)
    # Deliberately keep headers and footers empty.
    for s in doc.sections:
        s.header.paragraphs[0].text = ""
        s.footer.paragraphs[0].text = ""

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Aptos"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
    normal.font.size = Pt(10.5)

    body = styles["Body Text"]
    body.font.name = "Aptos"
    body._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
    body.font.size = Pt(10.5)
    body.paragraph_format.line_spacing = 1.15
    body.paragraph_format.space_after = Pt(7)

    title = styles["Title"]
    title.font.name = "Aptos Display"
    title._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos Display")
    title.font.size = Pt(24)
    title.font.color.rgb = RGBColor(0, 0, 0)
    title.paragraph_format.space_after = Pt(14)
    # Remove the built-in Word title-rule residue so the cover remains plain.
    title_ppr = title._element.get_or_add_pPr()
    for element in list(title_ppr):
        if element.tag == qn("w:pBdr"):
            title_ppr.remove(element)

    for level, size in ((1, 15), (2, 12)):
        style = styles[f"Heading {level}"]
        style.font.name = "Aptos Display"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos Display")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(14 if level == 1 else 9)
        style.paragraph_format.space_after = Pt(5)
        style.paragraph_format.keep_with_next = True

    bullet = styles["List Bullet"]
    bullet.font.name = "Aptos"
    bullet._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
    bullet.font.size = Pt(10.5)
    bullet.paragraph_format.space_after = Pt(2)
    bullet.paragraph_format.line_spacing = 1.0
    bullet.paragraph_format.keep_with_next = False
    bullet.paragraph_format.keep_together = False


def cover_page(doc):
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(58)
    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(title, "Zero Trust Network Access Control System")
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(38)
    add_text(subtitle, "Project Progress Report", size=16)

    intro = doc.add_paragraph(style="Body Text")
    intro.alignment = WD_ALIGN_PARAGRAPH.CENTER
    intro.paragraph_format.left_indent = Inches(0.4)
    intro.paragraph_format.right_indent = Inches(0.4)
    add_text(
        intro,
        "Development of a Zero Trust Network Access Control System Using Machine Learning Based Behavioral Authentication",
        italic=True,
        size=11,
    )
    doc.add_paragraph().paragraph_format.space_after = Pt(30)

    details = doc.add_table(rows=4, cols=2)
    details.autofit = False
    details.columns[0].width = Inches(1.8)
    details.columns[1].width = Inches(4.35)
    fields = [
        ("Prepared for", "Client"),
        ("Prepared by", "Oso Akinyemi Seun"),
        ("Project status", "Prototype and research validation in progress"),
        ("Report date", "December 2026"),
    ]
    for i, (label, value) in enumerate(fields):
        for j, text in enumerate((label, value)):
            cell = details.cell(i, j)
            cell.width = Inches((1.8, 4.35)[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_border(cell)
            set_cell_margins(cell, top=130, start=140, bottom=130, end=140)
            if j == 0:
                set_cell_shading(cell, MID_BLUE)
            p = cell.paragraphs[0]
            add_text(p, text, bold=(j == 0), size=10)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    configure_document(doc)
    cover_page(doc)

    add_heading(doc, "Executive Summary")
    add_body(
        doc,
        "The project has progressed from a system design into a working local prototype with a controlled research workflow. The implementation combines identity assurance, consent-gated behavioural data collection, model lifecycle controls, and fail-closed access enforcement. Five pseudonymous participants completed the approved genuine-session collection process, and candidate behavioural-authentication models were created and evaluated without activating any model for access decisions.",
    )
    add_body(
        doc,
        "The current result is a demonstrable zero-trust behavioural-access prototype and a defensible foundation for the next validation stage. It is not presented as a production deployment or as evidence that the system can already distinguish genuine users from impostors. The held-out dataset contains genuine sessions only, so impostor-detection metrics and a justified production threshold are not yet available.",
    )

    add_heading(doc, "Project Objective")
    add_body(
        doc,
        "The project is developing a network access-control system that does not grant ongoing trust solely because a user completed an initial sign-in. Instead, access decisions combine verified identity and multi-factor authentication with a privacy-limited behavioural signal collected only inside the approved portal. The objective is to support a measured response when evidence is insufficient or when future validated behavioural evidence indicates elevated risk.",
    )

    add_heading(doc, "Work Completed")
    add_table(
        doc,
        ["Work area", "Completed work", "Current status"],
        [
            ("Identity and authentication", "Implemented an OpenID Connect Authorization Code flow with PKCE, role-based access, and time-based one-time-password multi-factor authentication.", "Working in the local research environment"),
            ("Zero-trust enforcement", "Implemented a protected-resource path that fails closed when a session is unauthenticated, inactive, insufficiently enrolled, or unsupported by approved evidence.", "Working and locally verified"),
            ("Consent and privacy", "Added active consent as a prerequisite for collection and limited the portal to approved numeric behavioural aggregates. Passwords, OTP values, typed content, screenshots, raw pointer paths, and off-portal activity are excluded.", "Implemented and used during collection"),
            ("Research collection", "Completed five consented pseudonymous enrolments. Each participant completed seven genuine sessions on separate collection occasions.", "35 non-synthetic behavioural windows collected"),
            ("Model lifecycle", "Created three candidate model families for each participant: robust distance, Isolation Forest, and one-class SVM. Candidate creation is separate from activation.", "15 candidate models created; none active"),
            ("Held-out evaluation", "Evaluated every candidate using fixed session-grouped train, validation, and test partitions, with server-side records of coverage and score distributions.", "15 candidates evaluated; no promotion decision"),
            ("Administration and traceability", "Provided MFA-protected administrator controls, audit events, model registry views, controlled evaluation actions, and local operating documentation.", "Implemented and locally verified"),
        ],
        [1.45, 3.95, 1.45],
    )

    add_heading(doc, "Verified Evidence to Date")
    add_body(doc, "The following evidence is based on the recorded local implementation and approved research workflow. The figures describe the current study dataset, not a claim of operational detection accuracy.")
    add_table(
        doc,
        ["Measure", "Recorded result", "Meaning"],
        [
            ("Participants", "5 pseudonymous participant accounts", "All completed active consent and completed research enrolment."),
            ("Genuine behavioural windows", "35", "Seven approved non-synthetic windows were collected for each participant across seven sessions."),
            ("Candidate models", "15", "Five robust-distance, five Isolation Forest, and five one-class SVM candidates were created."),
            ("Held-out evaluation", "15 candidates completed", "Each used five training sessions, one genuine validation session, and one genuine test session."),
            ("Activated models", "0", "No model has been permitted to influence access authorization."),
            ("Impostor-labelled attempts", "0", "False-acceptance, false-rejection, ROC, precision, recall, and similar impostor metrics cannot yet be reported."),
        ],
        [1.65, 1.7, 3.5],
    )

    add_heading(doc, "Final Implementation Verification")
    add_body(
        doc,
        "A final local verification completed on 8 December 2026. The backend quality, unit, integration, and security checks passed with 86 tests. Both web applications completed their type checks and production builds, and their dependency audits reported no known vulnerabilities. The local Compose configurations and production Caddy configuration also validated successfully.",
    )
    add_body(
        doc,
        "Both isolated environments returned healthy status responses. The research database retained the expected 35 genuine windows, five pseudonymous participants, 15 candidate models, stored training manifests, and stored held-out evaluation summaries. The sandbox remained separate, containing nine synthetic windows across two sandbox identities, no research-eligible windows, and no model versions. These checks confirm implementation integrity and data separation; they do not establish production readiness or behavioural detection accuracy.",
    )

    add_heading(doc, "What the System Can Demonstrate Now")
    add_bullets(
        doc,
        [
            "A consented user can sign in with multi-factor authentication and begin a controlled behavioural-enrolment process.",
            "The portal can collect only the approved privacy-limited behavioural aggregates and preserve an auditable record of the collection and model-lifecycle steps.",
            "The system can train several one-class candidate approaches from session-separated genuine data and retain fixed train, validation, and test partitions.",
            "An MFA-authenticated administrator can evaluate candidate models without silently promoting or activating them.",
            "The protected-resource path can deny access safely when required evidence, valid session state, consent, or authorization conditions are not present.",
            "The project can be demonstrated locally as an integrated architecture for continuous zero-trust access control and research validation.",
        ],
    )

    add_heading(doc, "Current Position and Important Limits")
    add_body(
        doc,
        "The project has completed the initial genuine-user collection, candidate training, and session-separated evaluation stages. These steps establish that the workflow operates end to end and that each candidate can be fitted and scored from the approved data. They do not establish that one model is better than another, because raw anomaly scores from different model families are not calibrated to a shared scale.",
    )
    add_body(
        doc,
        "No labelled impostor or negative-test data has been used in the research dataset. Therefore, the project does not yet claim false-acceptance or false-rejection rates, a detection threshold, or real-world protection effectiveness. No candidate has been promoted, and no behavioural model is currently active in access authorization. This is a deliberate control: the access path remains fail closed until a future approval and evidence review support an activation decision.",
    )
    add_body(
        doc,
        "The current environment is loopback-only and intended for controlled development and research. It is not yet a production service with organizational DNS, TLS certificates, enterprise integration, external security testing, operational monitoring, or a deployment approval.",
    )

    add_heading(doc, "Next Achievable Deliverables")
    add_table(
        doc,
        ["Stage", "Deliverable", "Condition for completion"],
        [
            ("1", "Approved supplementary evaluation plan", "Agree the purpose, success criteria, sample size, safeguards, and handling of any designated sandbox negative examples."),
            ("2", "Threshold and model-selection analysis", "Use sufficiently powered, session-separated evaluation data. Compare only measures that are methodologically valid and document the selection decision."),
            ("3", "Controlled access-response validation", "Demonstrate the configured response pathway such as step-up authentication, restriction, or revocation in an isolated approved test environment."),
            ("4", "Production-readiness package", "Complete deployment design, TLS and identity integration, logging and monitoring, security review, privacy review, backup/recovery procedure, and operational acceptance testing."),
        ],
        [0.55, 2.45, 3.85],
    )

    add_heading(doc, "Privacy and Security Safeguards")
    add_body(
        doc,
        "The design uses pseudonymous study identities and does not require personal names in the research portal. Collection is consent-gated and scoped to the portal. It excludes credentials, one-time codes, free-text content, screenshots, raw pointer trajectories, and activity outside the portal. Administrator functions require both the administrator role and verified multi-factor authentication. Candidate training, evaluation, promotion, and access enforcement are separated so that an unreviewed model cannot become active by accident.",
    )

    add_heading(doc, "Conclusion")
    add_body(
        doc,
        "The project has reached a meaningful implementation milestone: a functioning, documented zero-trust behavioural-access prototype with genuine participant collection, candidate modelling, and controlled held-out evaluation. The appropriate next step is not to activate a model immediately. It is to complete a separately approved validation phase that can support a defensible threshold and model-selection decision, followed by production-readiness work if deployment is required.",
    )

    doc.core_properties.title = "Zero Trust Network Access Control System Project Progress Report"
    doc.core_properties.author = "Oso Akinyemi Seun"
    doc.core_properties.subject = "Client progress report"
    doc.core_properties.comments = ""
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
