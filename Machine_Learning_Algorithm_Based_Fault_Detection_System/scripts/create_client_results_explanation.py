from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "CLIENT_RESULTS_EXPLANATION"
OUT_FILE = OUT_DIR / "CLIENT_RESULTS_EXPLANATION.docx"

NAVY = "17365D"
PALE_BLUE = "EAF2F8"
LIGHT_GRAY = "D9D9D9"
BLACK = RGBColor(0, 0, 0)


def set_font(run, size=11, bold=False, color=BLACK):
    run.font.name = "Aptos"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def remove_paragraph_borders(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    for border in list(p_pr.findall(qn("w:pBdr"))):
        p_pr.remove(border)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def borders(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    tbl_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), LIGHT_GRAY)
        tbl_borders.append(element)
    tc_pr.append(tbl_borders)


def cell_text(cell, text, *, bold=False, white=False, center=False, size=9.5):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.space_before = Pt(0)
    run = paragraph.add_run(str(text))
    set_font(run, size=size, bold=bold, color=RGBColor(255, 255, 255) if white else BLACK)
    borders(cell)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.autofit = False
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    header = table.rows[0].cells
    for index, value in enumerate(headers):
        header[index].width = Inches(widths[index])
        shade(header[index], NAVY)
        cell_text(header[index], value, bold=True, white=True, center=True)
    for row_index, values in enumerate(rows):
        cells = table.add_row().cells
        for index, value in enumerate(values):
            cells[index].width = Inches(widths[index])
            if row_index % 2 == 1:
                shade(cells[index], PALE_BLUE)
            numeric = index > 0 and len(headers) > 3
            cell_text(cells[index], value, center=numeric)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_heading(doc, text, level=1):
    paragraph = doc.add_paragraph(style=f"Heading {level}")
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    paragraph.paragraph_format.space_after = Pt(5)
    run = paragraph.add_run(text)
    set_font(run, size=14 if level == 1 else 12, bold=True)
    return paragraph


def add_body(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(7)
    paragraph.paragraph_format.line_spacing = 1.15
    run = paragraph.add_run(text)
    set_font(run)
    return paragraph


def add_bullets(doc, items):
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.paragraph_format.line_spacing = 1.1
        run = paragraph.add_run(item)
        set_font(run, size=10.5)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    set_font(run, size=9)


def build_document():
    OUT_DIR.mkdir(exist_ok=True)
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
    normal.font.size = Pt(11)
    normal.font.color.rgb = BLACK
    for style_name in ("Title", "Heading 1", "Heading 2"):
        style = document.styles[style_name]
        style.font.name = "Aptos"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
        style.font.color.rgb = BLACK

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title.paragraph_format.space_after = Pt(6)
    remove_paragraph_borders(title)
    title_run = title.add_run("Client Results Explanation")
    set_font(title_run, size=22, bold=True)
    subtitle = document.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(12)
    sub_run = subtitle.add_run("Three Phase Machine Learning Fault Detection System")
    set_font(sub_run, size=13)
    project = document.add_paragraph()
    project.paragraph_format.space_after = Pt(14)
    project_run = project.add_run("Development of Machine Learning Algorithm Based Fault Detection in a Three Phase Power Distribution Network")
    set_font(project_run, size=10.5)

    add_heading(document, "Purpose")
    add_body(document, "I developed and tested a three-phase electrical fault-detection system that combines a Kirchhoff-based network model, OpenDSS electrical simulation, a Neural Network for fault detection, and a Support Vector Machine for fault classification. This brief explains what the verified results mean in practical terms.")
    add_body(document, "The system is technically verified for client review and research demonstration. The results are from a representative 400 V, 50 Hz simulated network. They are not field measurements, a relay setting study, or approval to place the software in service as a protection device.")

    add_heading(document, "What I Developed and Tested")
    add_body(document, "I modelled a radial three-phase network with four buses: source, main, process, and utility. The system uses a grounded-wye source and load connection, phase order ABC, phase-domain feeder impedance matrices, and deliberately unbalanced loads. I implemented the power-flow calculation independently in Python and compared it with an equivalent OpenDSS model.")
    add_body(document, "I also created explicit normal, LG, LL, LLG, and LLL fault scenarios. The Neural Network decides whether the electrical condition is NORMAL or FAULT. When it identifies a fault, the Support Vector Machine assigns the fault class LG, LL, LLG, or LLL.")

    add_heading(document, "Electrical Model Results")
    add_body(document, "The normal network benchmark supplied 194.000 kW and 65.000 kvar of load. The calculated source input was 198.774 kW and 67.975 kvar. The difference is the feeder loss calculated by the model, approximately 4.774 kW and 2.975 kvar.")
    add_table(document,
              ["Verification item", "Recorded result", "What it means"],
              [
                  ["Solver convergence", "8 iterations", "The calculation reached a stable solution."],
                  ["KCL residual", "2.8422e-14 A", "Current balance is numerically satisfied."],
                  ["KVL residual", "0 V", "Voltage-drop balance is numerically satisfied."],
                  ["Power-balance residual", "6.1808e-10 %", "Input, load, and loss values are consistent."],
                  ["OpenDSS voltage difference", "0.00644 %", "The Python and OpenDSS solutions closely agree."],
                  ["OpenDSS loss difference", "0.00668 %", "Both implementations calculate nearly the same losses."],
              ],
              [1.55, 1.25, 3.85])
    add_body(document, "The Python and OpenDSS comparison confirms close agreement between the two software implementations for the recorded steady-state case. It does not prove that the representative model is identical to a particular physical facility.")

    add_heading(document, "Fault Simulation Results")
    add_body(document, "I ran a 13-scenario demonstration batch: one normal operating case and LG, LL, LLG, and LLL cases at the main, process, and utility buses. Every simulation completed successfully and exported three-phase measurements and metadata.")
    add_table(document,
              ["Demonstration check", "Result", "Meaning"],
              [
                  ["Electrical simulations", "13 of 13 SUCCESS", "All requested scenarios solved and exported results."],
                  ["Normal operating case", "NORMAL predicted", "The system did not raise a fault in the demonstration normal case."],
                  ["Fault detection", "12 of 12 FAULT predicted", "The detector identified every demonstration fault case as a fault."],
                  ["Exact hybrid fault labels", "8 of 13 cases", "Some fault types were confused; this is not a simulation failure."],
              ],
              [1.65, 1.25, 3.75])
    add_body(document, "This small demonstration batch shows that the complete workflow runs. The final held-out evaluation below is the appropriate performance measure because it uses a larger, event-separated test set.")

    add_heading(document, "Final Held Out Evaluation")
    add_body(document, "I evaluated the final models on 144 held-out simulated events from a 960-event data set. The train, validation, and test split was 672, 144, and 144 events, with 29 electrical features per event.")
    add_table(document,
              ["System or task", "Accuracy", "Precision", "Recall", "F1 score"],
              [
                  ["Neural Network NORMAL or FAULT detection", "84.03%", "100.00%", "68.06%", "80.99%"],
                  ["Conventional current threshold", "75.00%", "83.33%", "62.50%", "71.43%"],
                  ["SVM fault-only classification", "77.78%", "81.25%", "77.78%", "78.35%"],
                  ["Complete NN-SVM hybrid diagnosis", "82.64%", "92.08%", "72.22%", "78.95%"],
              ],
              [2.75, 0.85, 0.85, 0.85, 0.85])
    add_body(document, "The Neural Network made no false fault alarms on this held-out test set, which gives it 100.00% precision. However, it missed 23 of 72 fault events, giving a recall of 68.06%. This is an important limitation. The system should be treated as a research and decision-support tool until it has been validated against the operating conditions and protection requirements of the intended site.")
    add_body(document, "The SVM result applies when an event is already known to be a fault. The hybrid result is the full operating sequence: first decide whether there is a fault, then decide the fault class. The hybrid system classified 119 of 144 held-out events correctly across NORMAL, LG, LL, LLG, and LLL.")

    add_heading(document, "Why the Comparison Matters")
    add_body(document, "The Neural Network detector achieved an F1 score of 80.99%, compared with 71.43% for the conventional current-threshold method. The result shows that the model uses more of the measured electrical pattern than a single current limit. It does not remove the need for engineering review, protection coordination, or a physical validation programme.")

    add_heading(document, "Computational Results")
    add_table(document,
              ["Measure", "Recorded value", "Interpretation"],
              [
                  ["Neural Network parameters", "2,041", "Size of the trained detector."],
                  ["SVM support vectors", "168", "Number of stored SVM reference vectors."],
                  ["Feature extraction", "0.0461 ms", "Development-computer observation per sample."],
                  ["Neural Network inference", "0.9244 ms", "Development-computer observation per sample."],
                  ["Complete hybrid inference", "0.9722 ms", "Development-computer observation per sample."],
              ],
              [2.0, 1.25, 3.4])
    add_body(document, "These recorded times show that the software ran quickly in the development environment. They are not guaranteed protection response times and must not be used as relay-trip-time claims.")

    add_heading(document, "Software Verification and Client Readiness")
    add_body(document, "I ran the full automated test suite, and all 19 tests passed. The tests cover the three-phase source and topology, Kirchhoff current and voltage laws, solver convergence, OpenDSS agreement, data quality and splits, model persistence, fault scenarios, hybrid inference, metric calculations, and the Streamlit interface controls.")
    add_body(document, "I also ran the client diagnostic. It completed 9 PASS checks, including dependency loading, configuration loading, solver convergence, OpenDSS operation, model loading, a normal simulation, an LG simulation, and result export. The final client ZIP was tested after extraction to a fresh short Windows path.")

    add_heading(document, "Important Limits Before Operational Use")
    add_bullets(document, [
        "The network parameters are representative assumptions, not measurements from a client facility.",
        "OpenDSS provides steady-state RMS phasor snapshots. It does not provide electromagnetic-transient waveforms or relay trip times in this study.",
        "The model performance is based on simulated events. A site-specific deployment requires field or laboratory validation, protection-coordination review, and acceptance testing.",
        "Performance decreases for some high-resistance fault cases. In the recorded 1 to 10 ohm band, hybrid accuracy was 18.18%.",
        "Extract the client ZIP to a short local Windows path, such as C:\\Three_Phase_Fault_Detection. Deeply nested paths can prevent DSS-Python from loading its native library.",
    ])

    add_heading(document, "What I Recommend Next")
    add_body(document, "I recommend using the delivered package to review the three-phase network, reproduce the demonstrated fault scenarios, and discuss the model outputs with the electrical and protection teams. Before operational use, replace representative parameters with site data and complete the appropriate field, laboratory, protection, and client acceptance checks.")

    add_heading(document, "Evidence Used in This Explanation")
    add_body(document, "The numerical values in this document are taken from the same final result records used in the MEng report: objective I verification, objective III batch diagnoses, objective IV evaluation summary, computational timing, threshold comparison, and sensitivity results. The final project closure report records the technical decision and the remaining academic and external approval requirements.")

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.space_before = Pt(6)
    footer_run = footer.add_run("Client Results Explanation | Page ")
    set_font(footer_run, size=9)
    add_page_field(footer)

    document.save(OUT_FILE)
    print(OUT_FILE)


if __name__ == "__main__":
    build_document()
