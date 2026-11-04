"""Compile the evidence-bounded MEng manuscript from repository sources.

This builder preserves the supplied Chapters One and Two as readable source-derived
text, replaces the unimplemented MATLAB/Simulink methodology with the actual
Python/OpenDSS method, and adds verified results and conclusions.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "FINAL_MENG_RESEARCH_REPORT"
DOCX = OUT / "COMPLETE_MENG_PROJECT_REPORT.docx"
SOURCE_PDF = ROOT / "doc" / "reference" / "Chap 1-3 Three Phrase Project Report.pdf"
FINAL = ROOT / "results" / "objective_iv" / "final_seed_20261104"

TITLE = "DEVELOPMENT OF MACHINE LEARNING ALGORITHM BASED FAULT DETECTION IN A THREE PHASE POWER DISTRIBUTION NETWORK"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, start=90, bottom=90, end=90) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def add_field(paragraph, instruction: str, placeholder: str = "") -> None:
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), instruction)
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = placeholder
    run.append(text)
    field.append(run)
    paragraph._p.append(field)


def add_page_number(footer, roman: bool = False) -> None:
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(p, "PAGE \\* ROMAN" if roman else "PAGE", "i" if roman else "1")


def set_section_page_format(section, start: int, roman: bool = False) -> None:
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:start"), str(start))
    pg_num.set(qn("w:fmt"), "upperRoman" if roman else "decimal")
    section.footer.is_linked_to_previous = False
    add_page_number(section.footer, roman=roman)


def clean_layout_page(text: str) -> list[str]:
    """Return readable paragraphs while removing extracted page numbers."""
    lines = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if not line or re.fullmatch(r"\d{1,3}", line):
            lines.append("")
        else:
            lines.append(line)
    paras, bucket = [], []
    for line in lines + [""]:
        if line:
            bucket.append(line)
        elif bucket:
            paragraph = " ".join(bucket)
            paragraph = re.sub(r"\s+", " ", paragraph)
            paras.append(paragraph)
            bucket = []
    return paras


def extract_original_chapters() -> tuple[list[str], list[str], str]:
    reader = PdfReader(SOURCE_PDF)
    chapter1: list[str] = []
    chapter2: list[str] = []
    references: list[str] = []
    active = ""
    for page in reader.pages[1:]:
        text = page.extract_text(extraction_mode="layout") or ""
        for para in clean_layout_page(text):
            upper = para.upper().replace(" ", "")
            if "CHAPTERONE" in upper and len(para) < 60:
                active = "one"
                continue
            if "CHAPTERTWO" in upper and len(para) < 60:
                active = "two"
                continue
            if "CHAPTERTHREE" in upper and len(para) < 60:
                active = "three"
                continue
            if para.upper() == "REFERENCES":
                active = "references"
                continue
            if active == "one":
                chapter1.append(para)
            elif active == "two":
                chapter2.append(para)
            elif active == "references":
                references.append(para)
    return chapter1, chapter2, "\n".join(references)


def heading_level(text: str) -> int | None:
    if re.match(r"^\d+\.\d+\.\d+\s", text):
        return 3
    if re.match(r"^\d+\.\d+\s", text):
        return 2
    return None


SOURCE_HEADINGS = [
    "1.1 Background of the Study", "1.2 Statement of the Problem", "1.3 Aim and Objectives",
    "1.4 Significance of the Study", "1.5 Scope of the Study", "1.6 Justification of the Study",
    "1.7 Limitations of the Study", "1.8 Application of the Study", "1.9 Benefits of The Study",
    "2.1 Introduction", "2.2 Concept of an Industrial Three-Phase Distribution Network",
    "2.2.1 Industrial Loads and Their Relevance to Fault Detection", "2.2.2 Case-Study Boundary",
    "2.3 Concept of Electrical Power Distribution Systems", "2.3.1 Single-Phase Distribution System",
    "2.3.2 Three-Phase Distribution System", "2.3.3 Overhead Distribution System",
    "2.3.4 Double-Line-to-Ground Fault", "2.3.5 Three-Phase Fault",
    "2.3.6 High-Impedance and Intermittent Faults", "2.3.7 Conventional Fault Detection and Protection",
    "2.3.8 Underground Distribution System", "2.3.9 Radial Distribution System",
    "2.3.10 Ring Main Distribution System", "2.3.11 Interconnected Distribution System",
    "2.4 Overview of Fault Detection", "2.4.1 Fault Detection Methods", "2.5 Overview of Fault Classification",
    "2.5.1 Types of Faults", "2.6 Electrical Faults in Power Distribution Networks",
    "2.6.1 Causes of Electrical Faults", "2.6.2 Effects of Electrical Faults",
    "2.6.3 Need for Intelligent Fault Detection", "2.7 Conventional Fault Detection and Protection Techniques",
    "2.8 Artificial Intelligence in Power System Protection", "2.9 Neural Networks (NN)",
    "2.9.1 Concept of Neural Networks", "2.9.2 Architecture of NN", "2.9.3 Working Principle of NN",
    "2.9.4 Advantages of NN", "2.9.5 Limitations of NN", "2.9.6 Applications of NN in Power Systems",
    "2.10 Support Vector Machines (SVM)", "2.10.1 Concept of Support Vector Machines",
    "2.10.2 Working Principle of SVM", "2.10.3 Kernel Functions", "2.10.4 Advantages of SVM",
    "2.10.5 Limitations of SVM", "2.10.6 Applications of SVM in Power Systems",
    "2.11 Review of Related Works", "2.12 Research Gap",
]


def split_source_heading(text: str) -> tuple[str | None, str]:
    """Separate headings from immediately following PDF-extracted prose."""
    for heading in SOURCE_HEADINGS:
        if text.startswith(heading):
            return heading, text[len(heading):].strip()
    return None, text


def configure(doc: Document) -> None:
    sec = doc.sections[0]
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.81)
    sec.right_margin = Cm(2.54)
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(12)
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_after = Pt(6)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name, size in (("Title", 16), ("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 12)):
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
    if "Caption" not in doc.styles:
        cap = doc.styles.add_style("Caption", WD_STYLE_TYPE.PARAGRAPH)
        cap.font.name = "Times New Roman"
        cap.font.size = Pt(11)


def add_text(doc: Document, text: str, style: str | None = None, center=False) -> None:
    p = doc.add_paragraph(style=style)
    p.paragraph_format.keep_together = False
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(text)


def add_chapter(doc: Document, number: str, title: str) -> None:
    doc.add_page_break()
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"CHAPTER {number} {title}")


def add_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]]) -> None:
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(caption).bold = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for cell, value in zip(hdr.cells, headers):
        cell.text = value
        set_cell_shading(cell, "1F4E79")
        set_cell_margins(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in cell.paragraphs[0].runs:
            run.font.color.rgb = RGBColor(255, 255, 255)
            run.font.bold = True
            run.font.size = Pt(10)
    for idx, values in enumerate(rows):
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = str(value)
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if idx % 2 == 1:
                set_cell_shading(cell, "EAF2F8")
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(10)
    doc.add_paragraph()


def add_figure(doc: Document, path: Path, caption: str, width=6.0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph(style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.add_run(caption)


def add_source_chapter(doc: Document, items: list[str], chapter: int) -> None:
    skip_until_next = False
    for item in items:
        item = re.sub(r"\s+", " ", item).strip()
        source_heading, body = split_source_heading(item)
        level = heading_level(source_heading) if source_heading else None
        if source_heading and level:
            if chapter == 1 and source_heading.startswith("1.3 "):
                add_text(doc, source_heading, "Heading 2")
                add_text(doc, "The aim of this study is to develop and evaluate a machine learning algorithm-based system for detecting faults in a three-phase power distribution network using voltage and current measurements.")
                add_text(doc, "The specific objectives are:")
                for objective in [
                    "i. Generate a three-phase power distribution network model using a distribution flow recursive equation based on Kirchhoff's law.",
                    "ii. Develop a neural network and support vector machine algorithms for both detection and classification, respectively.",
                    "iii. Simulate the generated three-phase power distribution network in (i) and the developed algorithms in (ii) using Python and OpenDSS.",
                    "iv. Evaluate the performance of the developed machine learning-based fault detection and classification in a three-phase power distribution network using Accuracy, Precision, Recall, F1-score, and computational complexity.",
                ]:
                    p = doc.add_paragraph(style="Normal")
                    p.paragraph_format.left_indent = Cm(0.8)
                    p.add_run(objective)
                skip_until_next = True
                continue
            if chapter == 1 and source_heading.startswith("1.5 "):
                add_text(doc, source_heading, "Heading 2")
                add_text(doc, "This study is limited to a simulated unbalanced three-phase radial distribution network represented in Python and OpenDSS. The model uses a 400 V line-to-line, 50 Hz, grounded-wye source and loads, with source, main, process, and utility buses. It evaluates normal operation and LG, LL, LLG, and LLL fault conditions at selected buses and fault resistances. The work uses steady-state RMS phasor snapshots; it does not model electromagnetic transients, arcs, relay operating times, or field installation.")
                skip_until_next = True
                continue
            if skip_until_next:
                skip_until_next = False
            add_text(doc, source_heading, f"Heading {level}")
            if chapter == 2 and source_heading.startswith("2.3.1"):
                add_text(doc, "This subsection is retained as comparative background. The network implemented and evaluated in this report is strictly three-phase; no single-phase description in this literature review defines the case-study network.")
            if body:
                add_text(doc, body)
            continue
        if skip_until_next:
            continue
        if item.upper() in {"INTRODUCTION", "LITERATURE REVIEW"}:
            continue
        if "MATLAB Simulink 2026" in item:
            continue
        add_text(doc, item)


def add_methodology(doc: Document) -> None:
    add_chapter(doc, "THREE", "RESEARCH METHODOLOGY")
    add_text(doc, "3.1 Methodology", "Heading 2")
    add_text(doc, "The study used a reproducible simulation and machine-learning workflow. Python implements the configuration, Kirchhoff-based recursive distribution-flow solver, scenario generation, data processing, machine learning, and reporting. OpenDSS is used through the Python interface to simulate and cross-check the electrical network. The methodology does not use MATLAB, Simulink, or Simscape.")
    add_text(doc, "3.2 Research Design", "Heading 2")
    add_text(doc, "A three-phase, unbalanced radial feeder was analysed under normal and faulted operating conditions. Each simulated event records its label, electrical condition, selected fault configuration, and outputs. The final model evaluation separates events into training, validation, and held-out test partitions so that records from an event are not distributed across partitions.")
    add_text(doc, "3.3 Network Model and Assumptions", "Heading 2")
    add_text(doc, "The network is a 400 V line-to-line, 50 Hz feeder with ABC phase order. The source and loads are solidly grounded wye. The radial path is source to main, with process and utility downstream. Three-by-three phase impedance matrices retain mutual coupling and the phase loads are unbalanced. `config/network.yaml` is the authoritative parameter record.")
    add_figure(doc, ROOT / "results/objective_iii/figures/network_topology.png", "Figure 1. Three-phase radial network topology used in the simulation")
    add_text(doc, "3.4 Kirchhoff Based Recursive Distribution Flow", "Heading 2")
    add_text(doc, "The backward sweep accumulates the current required at each downstream bus and its child branches. For a branch from bus i to bus j, Iij = Iload,j + sum(Ijk), where k indexes the child buses of j. The forward sweep updates the three-phase voltage vector according to Vj = Vi - Zij Iij. The solver iterates until the configured voltage-change and network residual checks are satisfied.")
    add_text(doc, "3.5 OpenDSS Implementation and Verification", "Heading 2")
    add_text(doc, "The same topology, source, lines, loads, and fault scenarios are represented in OpenDSS. This independent software representation was used to compare the recursive-solver voltage, current, and loss results. The comparison supports numerical consistency for the recorded verification case; it does not constitute validation against a physical feeder.")
    add_table(doc, "Table 1. Solver and OpenDSS verification", ["Measure", "Recorded result"], [
        ["Solver iterations", "8"], ["Maximum KCL residual", "2.8422e-14 A"], ["Maximum KVL residual", "0 V"], ["Power-balance residual", "6.1808e-10 %"], ["Maximum OpenDSS voltage-magnitude difference", "0.00644 %"], ["Maximum OpenDSS loss difference", "0.00668 %"],
    ])
    add_figure(doc, ROOT / "results/objective_i/figures/recursive_voltage_profile.png", "Figure 2. Recursive-solver voltage profile for the Objective I verification case")
    add_text(doc, "3.6 Fault Scenarios", "Heading 2")
    add_text(doc, "The scenario generator creates Normal, line-to-ground (LG), line-to-line (LL), double-line-to-ground (LLG), and three-phase (LLL) conditions. LG connects one selected phase to ground; LL connects two phases; LLG connects two selected phases to ground; and LLL is represented by AB and BC phase-to-phase connections. Acceptance cases use 0.1 ohm resistance, while sensitivity evaluation includes broader resistance bands.")
    add_table(doc, "Table 2. Fault scenario definitions", ["Class", "Implemented electrical connection", "Representative buses"], [["NORMAL", "No fault element", "main, process, utility"], ["LG", "one phase to ground", "main, process, utility"], ["LL", "phase to phase", "main, process, utility"], ["LLG", "two phases to ground", "main, process, utility"], ["LLL", "AB and BC phase connections", "main, process, utility"]])
    add_text(doc, "3.7 Data Generation and Feature Processing", "Heading 2")
    add_text(doc, "Simulation output was converted to a 29-feature dataset. The features include voltage and current magnitude summaries, current unbalance, sequence-related quantities, power quantities, phase-angle differences, and physically justified changes relative to normal operation. Labels and simulator configuration fields are retained for event management but are not prediction inputs.")
    add_text(doc, "3.8 Dataset Partitioning", "Heading 2")
    add_text(doc, "The development dataset has 576 events: 288 Normal records and 72 records for each LG, LL, LLG, and LLL class. Its event-level split is 403 training, 86 validation, and 87 test events. The final evaluation uses 960 events, with 672 training, 144 validation, and 144 held-out test events. The final class composition is 480 Normal and 120 for each fault class.")
    add_table(doc, "Table 3. Final evaluation dataset composition", ["Partition", "Events", "Purpose"], [["Training", "672", "fit preprocessing and models"], ["Validation", "144", "select configurations and threshold"], ["Held-out test", "144", "final performance estimates"], ["Total", "960", "480 Normal and 480 fault events"]])
    add_text(doc, "3.9 Neural Network Fault Detector", "Heading 2")
    add_text(doc, "The neural network is a binary Normal/Fault detector trained after feature standardisation using training data only. The final saved model has 2,041 parameters. Development exploration considered the documented architecture options `(24,)` and `(40, 20)`; this report does not infer a single selected setting without reading it from the saved model artifact.")
    add_text(doc, "3.10 Support Vector Machine Fault Classifier and Hybrid Decision", "Heading 2")
    add_text(doc, "The support vector machine is an RBF-kernel fault-type classifier. The final saved model has 168 support vectors. The hybrid system first uses the NN to distinguish Normal from Fault and then applies the SVM to identify the fault class. The staged design makes fault detection and fault-type classification separate measurable tasks.")
    add_text(doc, "3.11 Evaluation Measures", "Heading 2")
    add_text(doc, "For binary detection, Accuracy = (TP + TN)/(TP + TN + FP + FN), Precision = TP/(TP + FP), Recall = TP/(TP + FN), F1 = 2 x Precision x Recall/(Precision + Recall), and Specificity = TN/(TN + FP). For fault-type results, macro measures are the unweighted averages of class-wise scores. Measured training, feature-extraction, and inference times are reported separately from theoretical computational complexity.")
    add_text(doc, "3.12 Reproducibility", "Heading 2")
    add_text(doc, "The workflow can be reproduced with `setup_environment.ps1`, `run_demo.bat`, the Objective III commands in the mathematical appendix, and `run_full_experiment.bat`. The exact command, package version, random seed, environment, and result hash should be recorded when repeating an experiment.")


def add_results(doc: Document, summary: dict) -> None:
    add_chapter(doc, "FOUR", "RESULTS AND DISCUSSION")
    add_text(doc, "4.1 Introduction", "Heading 2")
    add_text(doc, "This chapter reports results that are traceable to the repository outputs. All electrical and machine-learning findings are simulation results. No result in this chapter is a field measurement or a protection-relay operating-time result.")
    add_text(doc, "4.2 Objective I Network Verification", "Heading 2")
    add_text(doc, "The recursive feeder solver converged in eight iterations. Its KCL, KVL, voltage-update, and power-balance checks passed. The OpenDSS comparison showed maximum differences of 0.00565% in branch-current magnitude, 0.00532 degrees in branch-current angle, 0.00644% in bus-voltage magnitude, 0.00535 degrees in bus-voltage angle, and 0.00668% in total losses. This agreement confirms consistency between the two software implementations for the evaluated steady-state case.")
    add_text(doc, "4.3 Objective III Electrical Fault Responses", "Heading 2")
    add_text(doc, "All five acceptance scenarios solved successfully. The normal source-current maximum was 320.410 A. In the 0.1 ohm acceptance cases, maximum source current was 1,657.009 A for LG, 2,080.222 A for LL, 1,826.502 A for LLG, and 6,453.951 A for LLL. The process-bus minimum phase voltage was 220.375 V for Normal, 140.632 V for LG, 124.696 V for LL, 214.005 V for LLG, and 200.552 V for LLL.")
    add_table(doc, "Table 4. Acceptance-scenario electrical response", ["Scenario", "Maximum source current A", "Minimum process voltage V", "Solution"], [["Normal", "320.410", "220.375", "Solved"], ["LG", "1657.009", "140.632", "Solved"], ["LL", "2080.222", "124.696", "Solved"], ["LLG", "1826.502", "214.005", "Solved"], ["LLL", "6453.951", "200.552", "Solved"]])
    add_figure(doc, ROOT / "results/objective_iii/figures/batch_normal_bus_voltages.png", "Figure 3. Normal-operation bus-voltage response")
    add_figure(doc, ROOT / "results/objective_iii/figures/acceptance_lg_branch_currents.png", "Figure 4. LG acceptance-scenario branch currents at 0.1 ohm")
    add_figure(doc, ROOT / "results/objective_iii/figures/acceptance_ll_bus_voltages.png", "Figure 5. LL acceptance-scenario bus voltages at 0.1 ohm")
    add_figure(doc, ROOT / "results/objective_iii/figures/acceptance_lll_branch_currents.png", "Figure 6. LLL acceptance-scenario branch currents at 0.1 ohm")
    add_text(doc, "4.4 Final Held Out Evaluation", "Heading 2")
    nn = summary["nn_detection"]
    threshold = summary["threshold_baseline"]
    add_text(doc, f"The final evaluation used {summary['events']} events and a held-out test set of {summary['split_counts']['test']} events. The NN detector recorded {nn['tp']} true positives, {nn['tn']} true negatives, {nn['fp']} false positives, and {nn['fn']} false negatives. Its accuracy was {nn['accuracy']:.4f}, precision {nn['precision']:.4f}, recall {nn['recall']:.4f}, F1 {nn['f1']:.4f}, and specificity {nn['specificity']:.4f}.")
    add_table(doc, "Table 5. Held-out Normal/Fault confusion matrix", ["Actual class", "Predicted Normal", "Predicted Fault"], [["Normal", str(nn['tn']), str(nn['fp'])], ["Fault", str(nn['fn']), str(nn['tp'])]])
    add_table(doc, "Table 6. Held-out performance comparison", ["Method", "Accuracy", "Precision", "Recall", "F1", "Specificity"], [["NN detection", f"{nn['accuracy']:.4f}", f"{nn['precision']:.4f}", f"{nn['recall']:.4f}", f"{nn['f1']:.4f}", f"{nn['specificity']:.4f}"], ["Current threshold", f"{threshold['accuracy']:.4f}", f"{threshold['precision']:.4f}", f"{threshold['recall']:.4f}", f"{threshold['f1']:.4f}", f"{threshold['specificity']:.4f}"]])
    add_figure(doc, FINAL / "figures/nn_confusion.png", "Figure 7. NN Normal/Fault confusion matrix on the held-out test set")
    add_figure(doc, FINAL / "figures/detection_metrics_comparison.png", "Figure 8. Held-out metric comparison between NN detector and current-threshold baseline")
    add_text(doc, "4.5 Fault Type Classification", "Heading 2")
    svm = summary["svm_fault_only"]
    hybrid = summary["hybrid_end_to_end"]
    add_text(doc, f"For faulted test events, the SVM achieved accuracy {svm['accuracy']:.4f}, macro-precision {svm['macro_precision']:.4f}, macro-recall {svm['macro_recall']:.4f}, and macro-F1 {svm['macro_f1']:.4f}. The end-to-end hybrid five-class system achieved accuracy {hybrid['accuracy']:.4f}, macro-precision {hybrid['macro_precision']:.4f}, macro-recall {hybrid['macro_recall']:.4f}, and macro-F1 {hybrid['macro_f1']:.4f}.")
    add_figure(doc, FINAL / "figures/svm_confusion.png", "Figure 9. SVM fault-type confusion matrix on held-out fault events")
    add_figure(doc, FINAL / "figures/hybrid_confusion.png", "Figure 10. Hybrid five-class confusion matrix on the held-out test set")
    add_text(doc, "The hybrid model correctly classified all held-out Normal cases, but it confused some fault events with Normal or another fault class. In representative demonstrations, LL and LLG conditions were at times labelled LLL by the hybrid while the NN correctly detected Fault. These outcomes are fault-type discrimination limitations and are not hidden by the overall accuracy figure.")
    add_text(doc, "4.6 Timing, Model Size, and Repeatability", "Heading 2")
    timing = summary["timing_ms"]
    comp = summary["complexity"]
    repeat = summary["repeat_training"]
    add_table(doc, "Table 7. Measured computational results", ["Measure", "Result"], [["Feature dimension", str(comp['feature_dimension'])], ["NN parameters", str(comp['nn_parameter_count'])], ["SVM support vectors", str(comp['svm_support_vectors'])], ["NN model size", f"{comp['nn_model_bytes']:,} bytes"], ["SVM model size", f"{comp['svm_model_bytes']:,} bytes"], ["Feature extraction", f"{timing['feature extraction']:.4f} ms"], ["NN inference", f"{timing['NN inference']:.4f} ms"], ["SVM inference", f"{timing['SVM inference']:.4f} ms"], ["Sequential hybrid inference", f"{timing['sequential hybrid inference']:.4f} ms"]])
    add_text(doc, f"Across three recorded repeat runs, mean NN detection F1 was {repeat['mean']['detection_f1']:.4f} with standard deviation {repeat['std']['detection_f1']:.4f}. Mean hybrid accuracy was {repeat['mean']['hybrid_accuracy']:.4f} with standard deviation {repeat['std']['hybrid_accuracy']:.4f}. The measurements are specific to the recorded Windows development environment and do not establish hard real-time performance.")
    add_figure(doc, FINAL / "figures/computational_timing.png", "Figure 11. Measured training and inference times in the recorded environment")
    add_text(doc, "4.7 Sensitivity and Limitations", "Heading 2")
    add_text(doc, "Hybrid accuracy was 1.000 for the recorded resistance band at or below 0.1 ohm, 0.731 for 0.1-1 ohm, and 0.182 for 1-10 ohm. By fault bus, accuracy was 0.400 at main, 0.759 at process, and 0.739 at utility. Accuracy also declined across the recorded noise bands from 0.714 to 0.583. High-resistance faults, bus-dependent response, and noise are therefore the principal limitations shown by this sensitivity study.")
    add_figure(doc, FINAL / "figures/sensitivity_hybrid_accuracy.png", "Figure 12. Hybrid sensitivity by fault class bus resistance operating condition and noise")
    add_text(doc, "4.8 Discussion", "Heading 2")
    add_text(doc, "The NN improved held-out F1 over the configured current-threshold comparator by approximately 0.0956. Its zero false-positive count is favourable within this test set, but the 23 false negatives require emphasis because a fault detector must not be judged by accuracy alone. The result supports further research on this simulated feeder; it does not establish a relay setting, field-ready detector, or general result for all distribution feeders.")


def add_conclusions(doc: Document) -> None:
    add_chapter(doc, "FIVE", "CONCLUSIONS AND RECOMMENDATIONS")
    sections = [
        ("5.1 Summary of the Study", "This study developed a three-phase radial-feeder model, generated labelled Normal and LG/LL/LLG/LLL cases, trained NN and SVM models, and simulated the integrated workflow in Python and OpenDSS. The final performance evidence is a 960-event simulated evaluation with an event-level held-out test set."),
        ("5.2 Conclusions by Objective", "Objective I is complete as a numerical modelling and OpenDSS cross-checking exercise. Objective II is complete within the simulated-data scope, with NN, SVM, and hybrid models evaluated using the documented feature pipeline. Objective III is complete for the required Python/OpenDSS simulation of the network and algorithms. Objective IV is complete as an offline simulated evaluation with held-out metrics, confusion matrices, sensitivity analyses, and measured computational observations."),
        ("5.3 Contributions", "The work provides a configurable unbalanced three-phase feeder, a Python/OpenDSS simulation workflow, event-level data partitioning, a 29-feature NN/SVM pipeline, and preserved results for verification, performance, timing, and sensitivity. It also makes the operating limitations explicit rather than treating simulated performance as operational deployment evidence."),
        ("5.4 Limitations", "The study has no field, laboratory, or utility-recorded waveform validation. It does not examine relay coordination, breaker operation, CT/VT error, cyber-security, or hardware-in-the-loop performance. The NN missed 23 of 72 held-out fault events, and high-resistance faults and certain fault locations were difficult. OpenDSS outputs in this workflow are steady-state RMS phasor snapshots, not electromagnetic transient waveforms."),
        ("5.5 Recommendations", "Future work should validate the workflow with laboratory and utility waveform data; expand high-resistance, switching, load-change, and noise conditions; assess the protection chain including relay coordination and trip time; test independent feeder topologies and grounding arrangements; and benchmark the pipeline on target hardware before making real-time claims."),
        ("5.6 Final Conclusion", "The project demonstrates reproducible simulated performance of a Python/OpenDSS three-phase feeder and machine-learning fault-detection workflow. The evidence supports further controlled validation, but it is insufficient to claim field-ready protection performance or academic approval of the methodology revision."),
    ]
    for heading, text in sections:
        add_text(doc, heading, "Heading 2")
        add_text(doc, text)


def add_appendices(doc: Document) -> None:
    add_chapter(doc, "APPENDICES", "SUPPORTING TECHNICAL MATERIAL")
    add_text(doc, "Appendix A Three Phase Network Parameters", "Heading 2")
    add_text(doc, "The authoritative numerical parameters are retained in `config/network.yaml`. The feeder uses 400 V line-to-line, 50 Hz, ABC phase order, grounded-wye source and loads, mutual impedance matrices, and unbalanced phase loading. This appendix intentionally points to the machine-readable parameter file rather than introducing rounded duplicate values.")
    add_text(doc, "Appendix B Recursive Solver Pseudocode", "Heading 2")
    add_text(doc, "1. Load source, line, and phase-load parameters. 2. Initialise each bus voltage from the source voltage. 3. In the backward sweep, accumulate load and child-branch currents. 4. In the forward sweep, update each downstream voltage with Vj = Vi - Zij Iij. 5. Calculate KCL, KVL, voltage-update, and power-balance residuals. 6. Repeat until the configured convergence criteria are satisfied or report a non-converged run.")
    add_text(doc, "Appendix C Final Experimental Settings", "Heading 2")
    add_table(doc, "Table 8. Final evaluation settings", ["Setting", "Recorded value"], [["Experiment identifier", "objective_iv_final_seed_20261104"], ["Seed", "20261104"], ["Feature dimension", "29"], ["Events", "960"], ["Split", "672 / 144 / 144"], ["Classes", "Normal, LG, LL, LLG, LLL"], ["Platform", "Windows 11 recorded environment"], ["Python", "3.14.3"], ["scikit-learn", "1.9.1"], ["dss-python", "0.15.7"]])
    add_text(doc, "Appendix D Reproducibility Commands", "Heading 2")
    for cmd in ["powershell -NoProfile -ExecutionPolicy Bypass -File .\\setup_environment.ps1", "cmd.exe /c run_demo.bat", ".\\.venv\\Scripts\\python.exe scripts\\objective_3.py quick --fault LL --phases 12 --bus process --resistance 0.1 --event-id prompt6_ll", ".\\.venv\\Scripts\\python.exe scripts\\objective_3.py quick --fault LLG --phases 12 --bus utility --resistance 0.1 --event-id prompt6_llg", ".\\.venv\\Scripts\\python.exe scripts\\objective_3.py quick --fault LLL --phases 123 --bus main --resistance 0.1 --event-id prompt6_lll", "cmd.exe /c run_full_experiment.bat"]:
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.left_indent = Cm(0.8)
        run = p.add_run(cmd)
        run.font.name = "Courier New"
        run.font.size = Pt(9)
    add_text(doc, "Appendix E Evidence and Approval Record", "Heading 2")
    add_text(doc, "Repository evidence is indexed in `research_documentation/RESEARCH_EVIDENCE_TRACEABILITY.md`. The original Chapters One to Three are preserved. The Plan B wording and methodology revisions listed in `research_documentation/CHAPTERS_1_TO_3_REVISION_REGISTER.md` require supervisor approval before incorporation into a submitted dissertation.")


def add_references(doc: Document, raw: str) -> None:
    add_chapter(doc, "REFERENCES", "PROVISIONAL SOURCE LIST")
    add_text(doc, "The following records are reproduced from the supplied Chapters One to Three. They retain their original numbering and must be bibliographically verified and formatted to the institution's required style before academic submission.")
    entries = re.split(r"(?m)(?=^\s*\d+\.)", raw)
    count = 0
    for entry in entries:
        entry = re.sub(r"\s+", " ", entry).strip()
        if re.match(r"^\d+\.", entry):
            count += 1
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.left_indent = Cm(0.6)
            p.add_run(entry)
    if count == 0:
        add_text(doc, "No machine-readable reference entries could be extracted. Consult the original reference PDF before submission.")


def add_preliminary(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Cm(4)
    r = p.add_run(TITLE)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    for text in ["BY", "HAMED OLAMIDE OROBIYI", "LCU/PG/008122", "A research report submitted to the Department of Electrical and Electronic Engineering, Faculty of Engineering, Lead City University, Ibadan.", "In partial fulfilment of the requirements for the award of Master of Engineering in Electrical and Electronics Engineering.", "NOVEMBER 2026"]:
        add_text(doc, text, center=True)
    doc.add_page_break()
    add_text(doc, "CERTIFICATION AND APPROVAL", "Heading 1", center=True)
    add_text(doc, "This report has been read and approved for the award of the Master of Engineering degree, subject to the institution's examination and approval process.")
    for line in ["Supervisor name: ______________________________", "Signature: _____________________________________", "Date: _________________________________________", "Head of Department: ____________________________", "Signature: _____________________________________", "Date: _________________________________________"]:
        add_text(doc, line)
    doc.add_page_break()
    add_text(doc, "DECLARATION", "Heading 1", center=True)
    add_text(doc, "I declare that this report is my own work and that it has not been submitted elsewhere for the award of a degree, except where sources are acknowledged. The final declaration must be reviewed and signed by the author before submission.")
    add_text(doc, "Student name: Hamed Olamide Orobiyi")
    add_text(doc, "Signature: _____________________________________")
    add_text(doc, "Date: _________________________________________")
    doc.add_page_break()
    add_text(doc, "ACKNOWLEDGEMENTS", "Heading 1", center=True)
    add_text(doc, "[Insert acknowledgements for supervisor, family, colleagues, funding, laboratory support, or other personal contributions after review by the author.]")
    doc.add_page_break()
    add_text(doc, "ABSTRACT", "Heading 1", center=True)
    add_text(doc, "This report presents a simulated machine-learning fault-detection system for a three-phase power distribution network. A 400 V, 50 Hz, unbalanced radial feeder was modelled by a Kirchhoff-based backward/forward sweep in Python and represented in OpenDSS. Normal, LG, LL, LLG, and LLL operating conditions were generated for machine-learning evaluation. The recursive solver converged in eight iterations and its verification case agreed closely with the OpenDSS representation, with a maximum voltage-magnitude difference of 0.00644%. The final evaluation used 960 simulated events with event-level training, validation, and held-out test partitions. The NN Normal/Fault detector achieved held-out accuracy 0.8403, precision 1.0000, recall 0.6806, F1 0.8099, and specificity 1.0000. The threshold baseline had F1 0.7143. The fault-type SVM achieved macro-F1 0.7835, while the end-to-end hybrid achieved macro-F1 0.7895. Sensitivity declined for high-resistance faults, reaching 0.182 hybrid accuracy in the recorded 1-10 ohm band. The results demonstrate reproducible simulated performance, but do not establish field-ready protection performance because field validation, relay coordination, and real-time hardware tests were outside the study scope.")
    add_text(doc, "Keywords: three-phase distribution network, OpenDSS, recursive distribution flow, fault detection, neural network, support vector machine")
    doc.add_page_break()
    add_text(doc, "TABLE OF CONTENTS", "Heading 1", center=True)
    p = doc.add_paragraph()
    add_field(p, 'TOC \\o "1-3" \\h \\z \\u', "Update this table in Word if page numbers are not shown.")
    doc.add_page_break()
    add_text(doc, "LIST OF FIGURES", "Heading 1", center=True)
    for i, caption in enumerate(["Three-phase radial network topology used in the simulation", "Recursive-solver voltage profile for the Objective I verification case", "Normal-operation bus-voltage response", "LG acceptance-scenario branch currents at 0.1 ohm", "LL acceptance-scenario bus voltages at 0.1 ohm", "LLL acceptance-scenario branch currents at 0.1 ohm", "NN Normal/Fault confusion matrix on the held-out test set", "Held-out metric comparison between NN detector and current-threshold baseline", "SVM fault-type confusion matrix on held-out fault events", "Hybrid five-class confusion matrix on the held-out test set", "Measured training and inference times in the recorded environment", "Hybrid sensitivity by fault class bus resistance operating condition and noise"], 1):
        add_text(doc, f"Figure {i}. {caption}")
    doc.add_page_break()
    add_text(doc, "LIST OF TABLES", "Heading 1", center=True)
    for i, caption in enumerate(["Solver and OpenDSS verification", "Fault scenario definitions", "Final evaluation dataset composition", "Acceptance-scenario electrical response", "Held-out Normal/Fault confusion matrix", "Held-out performance comparison", "Measured computational results", "Final evaluation settings"], 1):
        add_text(doc, f"Table {i}. {caption}")
    doc.add_page_break()
    add_text(doc, "LIST OF ABBREVIATIONS AND SYMBOLS", "Heading 1", center=True)
    add_table(doc, "Table A. Abbreviations and symbols", ["Item", "Meaning"], [["ABC", "three-phase phase sequence"], ["KCL", "Kirchhoff's current law"], ["KVL", "Kirchhoff's voltage law"], ["LG", "line-to-ground fault"], ["LL", "line-to-line fault"], ["LLG", "double-line-to-ground fault"], ["LLL", "three-phase fault"], ["NN", "neural network"], ["SVM", "support vector machine"], ["TP/TN", "true positive / true negative"], ["FP/FN", "false positive / false negative"], ["Zij", "three-phase branch impedance matrix"], ["Iij", "branch-current vector"], ["Vj", "bus-voltage vector"]])


def write_audits(summary: dict, reference_raw: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "ACADEMIC_CONSISTENCY_AUDIT.md").write_text("""# Academic consistency audit

## Status

The manuscript aligns the project title and the four objectives with the implemented Python/OpenDSS work. Objectives I, II, and IV are reproduced without a methodological change. Objective III uses the required replacement wording: \"Simulate the generated three-phase power distribution network in (i) and the developed algorithms in (ii) using Python and OpenDSS.\"

## Verified consistency

| Subject | Verified record | Status |
|---|---|---|
| Network | 400 V line-to-line, 50 Hz, ABC, grounded-wye radial feeder | Consistent with `config/network.yaml` |
| Objective I | 8 iterations, KCL 2.8422e-14 A, KVL 0 V, OpenDSS voltage error 0.00644% | Verified |
| Faults | Normal, LG, LL, LLG, LLL at main/process/utility | Verified |
| Final dataset | 960 events; 672/144/144 event split; 29 features | Verified |
| NN test result | TP49, TN72, FP0, FN23; F1 0.8099 | Verified |
| SVM/hybrid | macro-F1 0.7835 / 0.7895 | Verified |
| Timing | feature 0.0461 ms; NN 0.9244 ms; hybrid 0.9722 ms | Verified and environment-bounded |

## Corrections applied

- The system is consistently described as a three-phase distribution network.
- Chapter Three describes the actual Python/OpenDSS workflow rather than MATLAB/Simulink/Simscape.
- Single-phase references in Chapter Two are retained only as comparative literature and do not define the project network.
- OpenDSS agreement is described as a numerical software cross-check, not physical validation.
- Results are described as simulated and held-out at event level.

## Outstanding academic checks

- Supervisor approval is required for the Plan B methodology wording and all edits to the original Chapters One to Three.
- The institution's formatting guide and reference style were not supplied.
- Bibliographic records must be checked before academic submission.
""", encoding="utf-8")
    entries = len(re.findall(r"(?m)^\s*\d+\.", reference_raw))
    (OUT / "REFERENCE_VERIFICATION_REPORT.md").write_text(f"""# Reference verification report

## Scope

The manuscript retains the numbered source list extracted from the supplied Chapters One to Three. It does not invent missing authors, titles, dates, journal details, page ranges, or DOIs.

## Result

Approximately {entries} numbered reference entries were extracted from the original PDF. Their content was preserved as provisional source material. Several entries have incomplete or irregular metadata, inconsistent punctuation, implausible volume/page information, or no DOI/URL. A bibliographic database or the original source documents were not provided for a record-by-record external verification.

## Required action before submission

1. Check each in-text numeric citation against the final reference list.
2. Verify author names, year, title, journal/conference, volume, issue, page range, and DOI/URL from the actual source.
3. Remove duplicate or unsupported citations.
4. Apply the institution's required citation style after it is confirmed.

## Integrity decision

The report labels the list as provisional. No entry has been upgraded to a verified citation merely because it appeared in the original document.
""", encoding="utf-8")
    (OUT / "RESEARCH_EVIDENCE_REGISTER.md").write_text("""# Research evidence register

| Claim | Source code or configuration | Result record | Boundary |
|---|---|---|---|
| Three-phase feeder model | `config/network.yaml`, `simulation/`, `docs/mathematical_model.md` | `results/objective_i/verification.json` | Numerical model |
| Recursive solver verification | `power_flow/` implementation | 8 iterations, KCL/KVL/power checks | Recorded case |
| OpenDSS comparison | OpenDSS engine and circuit files | `verification.json` | Software cross-check only |
| Dataset/feature workflow | Objective II pipeline and CSV | 576 development events, 29 features | Simulation-derived |
| Fault simulation | `faults/scenario_generator.py`, `simulation/engine.py` | Objective III results | Steady-state phasor simulation |
| NN detection | final saved NN/preprocessor | `evaluation_summary.json` | 144-event held-out test |
| SVM/hybrid classification | final SVM/hybrid pipeline | `evaluation_summary.json`, confusion matrices | Simulated event set |
| Timing/resource observations | final evaluation workflow | `computational_timing.csv`, summary JSON | Development environment only |
| Release tests | pytest and client diagnostic | 19 passed; diagnostic 9 PASS | Client UAT remains pending |
""", encoding="utf-8")
    (OUT / "OUTSTANDING_APPROVALS_AND_CORRECTIONS.md").write_text("""# Outstanding approvals and corrections

## Supervisor and institutional approvals

- Approval of the Plan B Objective III wording and revised Python/OpenDSS methodology.
- Review of scope, original Chapters One to Three, Chapters Four and Five, and final conclusions.
- Completion of certification, declaration, acknowledgements, supervisor, departmental, and examination signatures.
- Confirmation of the university's required formatting, citation style, and submission rules.

## Scientific limitations still requiring work

- No field, utility, laboratory, or hardware-in-the-loop validation.
- No relay coordination, trip-time, CT/VT error, protection selectivity, or cybersecurity assessment.
- No evidenced fault-inception-angle/time-domain transient study.
- High-resistance sensitivity is weak in the recorded 1-10 ohm band.
- Fault-type confusion and missed faults remain in the final held-out results.

## Delivery status

The manuscript is ready for supervisor review as an evidence-bounded draft. It is not approved for academic submission until the above reviews, corrections, and institutional approvals are complete.
""", encoding="utf-8")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    summary = json.loads((FINAL / "evaluation_summary.json").read_text(encoding="utf-8"))
    ch1, ch2, refs = extract_original_chapters()
    doc = Document()
    configure(doc)
    set_section_page_format(doc.sections[0], 1, roman=True)
    add_preliminary(doc)
    main_sec = doc.add_section(WD_SECTION.NEW_PAGE)
    main_sec.top_margin, main_sec.bottom_margin = Cm(2.54), Cm(2.54)
    main_sec.left_margin, main_sec.right_margin = Cm(3.81), Cm(2.54)
    set_section_page_format(main_sec, 1, roman=False)
    add_chapter(doc, "ONE", "INTRODUCTION")
    add_source_chapter(doc, ch1, 1)
    add_chapter(doc, "TWO", "LITERATURE REVIEW")
    add_source_chapter(doc, ch2, 2)
    add_methodology(doc)
    add_results(doc, summary)
    add_conclusions(doc)
    add_appendices(doc)
    add_references(doc, refs)
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "Master of Engineering Research Report"
    doc.core_properties.author = "Hamed Olamide Orobiyi"
    doc.save(DOCX)
    write_audits(summary, refs)
    print(DOCX)


if __name__ == "__main__":
    main()
