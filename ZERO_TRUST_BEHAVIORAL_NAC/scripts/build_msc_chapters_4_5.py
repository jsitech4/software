from pathlib import Path
import sys
import zipfile

RUNTIME = Path(__file__).resolve().parents[1] / ".tmp-docx-runtime"
sys.path.insert(0, str(RUNTIME))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(r"C:\Users\PFG-ELECTRICAL-ENGR\Downloads\Akinyemi Msc Format.docx")
OUTPUT = ROOT / "deliverables" / "Zero_Trust_NAC_MSc_Chapters_4_and_5.docx"


def set_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def remove_borders(paragraph):
    ppr = paragraph._p.get_or_add_pPr()
    for child in list(ppr):
        if child.tag == qn("w:pBdr"):
            ppr.remove(child)


def remove_style_borders(style):
    ppr = style.element.find(qn("w:pPr"))
    if ppr is not None:
        for child in list(ppr):
            if child.tag == qn("w:pBdr"):
                ppr.remove(child)


def clear_doc(doc):
    body = doc._element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    for section in doc.sections:
        for container in (section.header, section.footer):
            for paragraph in list(container.paragraphs):
                paragraph._element.getparent().remove(paragraph._element)
            container.add_paragraph()


def configure(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.first_line_indent = Inches(0.35)
    normal.paragraph_format.keep_with_next = False
    normal.paragraph_format.keep_together = False
    for name, size, before, after in [("Heading 1", 14, 14, 8), ("Heading 2", 12, 12, 6), ("Heading 3", 12, 10, 4)]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.keep_with_next = True
    title = doc.styles["Title"]
    title.font.name = "Times New Roman"
    title._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    title._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    title.font.size = Pt(16)
    title.font.bold = True
    title.font.color.rgb = RGBColor(0, 0, 0)
    remove_style_borders(title)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        section.header_distance = Inches(0)
        section.footer_distance = Inches(0)


def para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, italic=False):
    p = doc.add_paragraph(style="Normal")
    p.alignment = align
    p.paragraph_format.first_line_indent = Inches(0.35) if indent else Inches(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    set_font(r, 12, italic=italic)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Inches(0)
    r = p.add_run(text)
    set_font(r, 14 if level == 1 else 12, bold=True)
    return p


def set_cell(cell, text, bold=False, center=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(str(text))
    set_font(r, 10, bold=bold)
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), "100")
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tc_pr.append(mar)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def borders(table):
    tbl_pr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "D9D9D9")
        b.append(el)
    tbl_pr.append(b)


def table(doc, headers, rows, widths):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    borders(t)
    for i, value in enumerate(headers):
        set_cell(t.rows[0].cells[i], value, bold=True, center=True)
        t.rows[0].cells[i].width = Inches(widths[i])
        shade(t.rows[0].cells[i], "1F4E78")
        for run in t.rows[0].cells[i].paragraphs[0].runs:
            run.font.color.rgb = RGBColor(255, 255, 255)
    for n, row in enumerate(rows):
        cells = t.add_row().cells
        for i, value in enumerate(row):
            set_cell(cells[i], value, center=(i == 0 or (len(row) <= 3 and i > 0)))
            cells[i].width = Inches(widths[i])
            if n % 2 == 1:
                shade(cells[i], "F2F6FA")
    doc.add_paragraph().paragraph_format.space_after = Pt(3)
    return t


def title_page(doc):
    p = doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    remove_borders(p)
    r = p.add_run("DEVELOPMENT OF A ZERO TRUST NETWORK ACCESS CONTROL SYSTEM USING MACHINE LEARNING BASED BEHAVIORAL AUTHENTICATION")
    set_font(r, 15, bold=True)
    for text, bold in [
        ("CHAPTERS FOUR AND FIVE", True),
        ("", False),
        ("OSO AKINYEMI SEUN", True),
        ("25/68LM011", False),
        ("", False),
        ("DEPARTMENT OF CYBERSECURITY", False),
        ("FACULTY OF COMMUNICATION", False),
        ("UNIVERSITY OF ILORIN", False),
        ("", False),
        ("NOVEMBER 2026", True),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(8 if text else 16)
        p.paragraph_format.line_spacing = 1.5
        set_font(p.add_run(text), 12, bold=bold)
    doc.add_page_break()


def chapter_four(doc):
    heading(doc, "CHAPTER FOUR")
    heading(doc, "RESULTS AND DISCUSSION")
    heading(doc, "4.1 Introduction", 2)
    para(doc, "This chapter presents the implementation and evaluation results of the zero trust network access control prototype. The results are reported at the level supported by the completed controlled-study record. They demonstrate that the research workflow, model-candidate creation path and session-grouped evaluation path operated as intended in a local, loopback-only environment. They do not demonstrate that a behavioural model can reliably identify impostors in deployment. That distinction is important because the study retained a genuine-only participant dataset and did not collect approved, labelled impostor attempts.")

    heading(doc, "4.2 Implementation Outcome", 2)
    para(doc, "The implemented prototype brings together identity assurance, consent-aware behavioural collection, server-side session handling, candidate-model management and protected-resource enforcement. Password authentication and time-based one-time passwords were handled by the identity provider. The participant portal required an active research-consent record before enrolment and collection could begin. The collector transmitted numerical interaction aggregates rather than text content, helping to limit unnecessary capture of personal activity. Administrative functions were separated from participant functions, while access to the protected path was designed to fail closed when the required evidence or policy state was absent.")
    para(doc, "This architecture reflects the zero trust principle that a successful sign-in should not create permanent trust. In the prototype, identity, consent, session state and later behavioural evidence are separate inputs to access policy. This is consistent with the resource-focused approach set out in NIST SP 800-207, which treats trust as explicit and continuously assessed rather than inherited from network location (Rose et al., 2020). The implementation also retained audit and rate-limiting controls so that security-relevant actions could be reviewed without recording credentials or detailed browsing content.")

    heading(doc, "4.3 Research Collection Result", 2)
    para(doc, "Five pseudonymous participants, identified as P01 to P05, completed seven approved collection sessions each. Each session contributed one genuine behavioural window, giving a total of 35 non-synthetic windows. The collection process was distributed over multiple days rather than repeated immediately to reach a numerical target. This reduced the likelihood that all observations would reflect one short interaction period and made session-level separation possible during later analysis.")
    table(doc, ["Measure", "Result", "Interpretation"], [
        ["Participants", "5", "Pseudonymous research accounts P01 to P05."],
        ["Approved sessions per participant", "7", "One genuine window from each session."],
        ["Non-synthetic behaviour windows", "35", "Research data eligible for candidate training."],
        ["Synthetic windows in research dataset", "0", "No local-demo data was used for research candidates."],
        ["Active research models", "0", "No model was authorised to affect protected access."],
    ], [1.55, 1.25, 3.70])
    para(doc, "The dataset is deliberately modest. Its value at this stage lies in proving the end-to-end research procedure and preserving session provenance, not in supporting broad population claims. Behavioural authentication studies are particularly sensitive to task design, participant variation and the way samples are partitioned; results from different protocols are not directly interchangeable (Killourhy & Maxion, 2009; Teh, Teoh, & Yue, 2013). The present study therefore treats the dataset as evidence for a controlled prototype evaluation rather than as a benchmark dataset.")

    heading(doc, "4.4 Candidate Model Creation", 2)
    para(doc, "After the seven-session condition was met, three candidate model families were created for every participant: robust distance, Isolation Forest and one-class support vector machine. This produced 15 candidate model versions. Candidate creation was intentionally separated from model promotion. A participant or administrator could create or evaluate a candidate through the authorised interface, but no interface action could make it active without a separate evidence-based decision.")
    table(doc, ["Candidate family", "Candidates", "Role in study"], [
        ["Robust distance", "5", "Distance-based genuine-profile candidate."],
        ["Isolation Forest", "5", "Unsupervised anomaly-scoring candidate."],
        ["One-class SVM", "5", "Boundary-based genuine-profile candidate."],
        ["Total", "15", "All candidates retained as non-active records."],
    ], [2.25, 1.15, 3.10])
    para(doc, "Using several one-class or anomaly-oriented families was appropriate for the available data because the research dataset contains genuine participant observations rather than approved examples of account takeover. However, anomaly detection does not remove the need for careful validation. An anomaly score is a model-specific quantity, not automatically a probability of impostor activity. Chandola, Banerjee and Kumar (2009) similarly note that anomaly-detection outcomes depend strongly on the assumptions embedded in the method and the characteristics of the data.")

    heading(doc, "4.5 Session Grouped Held Out Evaluation", 2)
    para(doc, "Every candidate was evaluated server-side with a fixed session-grouped split. For each participant, five sessions were used for training, one genuine session was held out for validation and one genuine session was held out for testing. Keeping complete sessions separate prevents the same short interaction window from appearing on both sides of the evaluation boundary. This is more defensible than randomly mixing records from the same session, which could allow temporal similarity to inflate apparent performance.")
    table(doc, ["Evaluation component", "Sessions per candidate", "Windows per candidate"], [
        ["Training", "5", "5 genuine windows"],
        ["Validation", "1", "1 genuine window"],
        ["Test", "1", "1 genuine window"],
        ["Candidates evaluated", "15", "All available candidates"],
    ], [2.60, 1.75, 2.15])
    para(doc, "The evaluation completed for all 15 candidates and confirmed that each could be fitted and scored with the selected session-separated procedure. Evaluation records included coverage and genuine-session anomaly-score distributions. These outcomes are useful operational evidence: they show that the system can preserve a deterministic split, run candidate scoring and retain the result without silently activating a model. They are not evidence of comparative security effectiveness.")

    heading(doc, "4.6 Interpretation of the Evaluation Result", 2)
    para(doc, "No false-acceptance rate, false-rejection rate, equal-error rate, receiver-operating-characteristic curve, precision, recall or impostor-detection accuracy is reported in this study. The reason is methodological, not a missing dashboard calculation. There were no approved, labelled impostor attempts in the research dataset, and only one genuine window was available for each validation and test partition. A threshold chosen from that evidence would not be credible for access control. In addition, raw score scales from robust distance, Isolation Forest and one-class SVM are not calibrated to a common unit, so a smaller or larger number from one family cannot fairly be treated as better than a number from another.")
    para(doc, "For those reasons, no candidate model was promoted and the number of active models remained zero. The no-promotion outcome is a positive control result for a zero trust prototype: the implementation did not convert incomplete evidence into an authorisation decision. Strong authentication, consent and policy enforcement remained available, while behavioural candidates stayed isolated from the protected-resource decision. This conservative outcome aligns with the principle that access decisions should be evidence-led and least-privilege rather than driven by an unvalidated model score (Rose et al., 2020; NIST, 2025).")

    heading(doc, "4.7 Implementation Verification", 2)
    para(doc, "A final local verification was completed after the evaluation workflow. The backend test suite completed 86 tests successfully, with two third-party joblib deprecation warnings related to future Python compatibility. The participant and administrator web applications both produced successful production builds. Dependency audit checks reported no known vulnerabilities in the checked packages, and base as well as production Compose configurations and the production Caddy configuration validated. The research and separate synthetic sandbox services both returned healthy loopback responses.")
    para(doc, "The separate sandbox remained outside the research evidence base. It contained only synthetic activity from designated demo accounts and had no research-eligible windows, candidates or active models. This separation matters because synthetic data can be useful for exercising interfaces and failure paths but must not be presented as participant behaviour or combined with research results. It also protects the integrity of the study by keeping the research findings traceable to the approved, consented collection process.")

    heading(doc, "4.8 Discussion", 2)
    para(doc, "The results show that it is feasible to implement behavioural authentication as a constrained component of zero trust access control without allowing it to become a substitute for identity assurance. The system proved the complete sequence from multi-factor sign-in and consent to multi-day collection, candidate creation, session-grouped evaluation and a no-promotion decision. It also demonstrated an important governance property: candidate models can exist for research analysis without silently changing a user's access rights.")
    para(doc, "The result should be read proportionately. It does not establish that any of the three algorithms is the best method, nor does it establish a deployable threshold. Instead, it identifies the next evidence needed before behavioural scores can influence access. This is consistent with prior behavioural-biometric literature, where reported performance depends heavily on the data, features, task and threat model used (Monaco, Bakelman, Cha, & Tappert, 2017). The present implementation provides a reproducible foundation for that later work while keeping current claims within the boundaries of the collected data.")


def chapter_five(doc):
    doc.add_page_break()
    heading(doc, "CHAPTER FIVE")
    heading(doc, "SUMMARY CONCLUSION AND RECOMMENDATIONS")
    heading(doc, "5.1 Summary of the Study", 2)
    para(doc, "This study developed a zero trust network access control prototype that combines multi-factor authentication, policy-based enforcement and machine-learning-based behavioural authentication. The work was motivated by the weakness of relying on a one-time login decision when valid credentials may later be used by someone other than the legitimate account holder. The design therefore treated behavioural evidence as a bounded supplementary signal, not as a replacement for passwords, time-based one-time passwords or access-control policy.")
    para(doc, "The prototype was implemented in a local, loopback-only research environment. It used pseudonymous participant accounts, explicit in-application consent, privacy-limited numerical interaction aggregates, server-side enrolment and session state, candidate-model records, auditability and a fail-closed protected-resource path. Five participants contributed seven approved genuine sessions each. This yielded 35 non-synthetic windows, from which 15 candidates across robust distance, Isolation Forest and one-class SVM families were created and evaluated with session-separated splits.")

    heading(doc, "5.2 Conclusion", 2)
    para(doc, "The study concludes that a privacy-aware behavioural-authentication workflow can be integrated into a zero trust NAC prototype while retaining strict separation between research scoring and access authorisation. The implementation successfully supported multi-factor identity assurance, consent gating, controlled collection, candidate creation and held-out evaluation. It also correctly refused to promote a candidate where the available evidence could not support a defensible behavioural threshold. This is an important result because an access-control system should be able to decline automation when the data is insufficient rather than translate every analytical output into a security decision.")
    para(doc, "At the current stage, the system should be understood as a verified research prototype, not a production behavioural-access mechanism. The genuine-only held-out evaluations show that models can be trained and scored with session-grouped data, but they do not measure how well the models distinguish legitimate activity from unauthorised use. No candidate is active, and no behavioural score is used to grant, deny or revoke protected access. The existing identity and policy controls continue to provide the active security boundary.")

    heading(doc, "5.3 Contributions of the Study", 2)
    table(doc, ["Contribution", "Practical value"], [
        ["Zero trust integration", "Combines identity, consent, session state and behavioural evidence without treating network location as trust."],
        ["Privacy-limited collection", "Uses numerical interaction aggregates rather than capturing typed content or private activity."],
        ["Candidate lifecycle control", "Separates candidate creation and evaluation from activation of an access-control decision."],
        ["Session-grouped evaluation", "Keeps training, validation and test sessions distinct to reduce leakage from the same session."],
        ["Research and sandbox separation", "Keeps consented participant evidence distinct from synthetic demo activity."],
    ], [2.25, 4.35])

    heading(doc, "5.4 Limitations", 2)
    para(doc, "The first limitation is sample size. The research dataset includes five participants and seven genuine windows per participant. This is sufficient to demonstrate the system workflow and a small session-grouped evaluation, but it is not sufficient for broad generalisation. The second limitation is that the data is genuine-only. Without separately approved, labelled negative examples, the study cannot calculate impostor-sensitive measures or justify a threshold for behavioural enforcement.")
    para(doc, "A third limitation is that each candidate has only one genuine validation window and one genuine test window. These small held-out partitions cannot support a reliable ranking between the candidate families. A fourth limitation is environmental scope. The implementation was verified locally and on loopback endpoints; it was not assessed as a public production deployment with organisational network infrastructure, external threat testing or operational service-level requirements. Finally, behavioural signals can vary with device, browser, task, fatigue and time. Future evidence must account for these sources of drift before an access decision depends on them.")

    heading(doc, "5.5 Recommendations", 2)
    para(doc, "Future work should first extend the genuine-data protocol through additional approved sessions spread over a longer period. More held-out sessions would permit a more stable assessment of genuine score variation and improve the evidence available for calibration. The same controlled task definition, consent process and session provenance should be maintained so that new observations remain comparable with the existing records.")
    para(doc, "If the research objective requires impostor-sensitive performance metrics, a separate ethics-approved sandbox protocol should be designed before data is collected. It should use designated demo identities and planned, labelled scenarios rather than participant passwords, one-time passwords or private activity. The protocol should define what constitutes a negative attempt, how data will be minimised, who may access it, how long it will be retained and which measurements will be reported. Only after adequate held-out evidence exists should the project consider family-specific calibration, a bounded threshold and a supervised policy experiment.")
    para(doc, "Any later activation should be staged. A sensible progression is to begin with passive monitoring or a non-blocking review signal, evaluate false alerts and usability, then consider step-up authentication before considering automatic restriction. Access policies should remain reversible, auditable and least-privilege. Operational deployment would also require separate work on institutional identity integration, TLS and DNS configuration, role and failure-mode testing, incident handling, privacy review and periodic model-drift monitoring.")

    heading(doc, "5.6 Final Remark", 2)
    para(doc, "The central lesson of this study is that behavioural authentication is most credible when it is treated as uncertain evidence inside a disciplined access-control process. The prototype developed in this work demonstrates that such evidence can be collected, analysed and governed without overstating what it proves. By retaining strong multi-factor authentication, explicit consent, session separation and a no-promotion decision where the evidence was insufficient, the project establishes a sound basis for the next controlled stage of zero trust behavioural-access research.")

    doc.add_page_break()
    heading(doc, "REFERENCES")
    refs = [
        "Chandola, V., Banerjee, A., & Kumar, V. (2009). Anomaly detection: A survey. ACM Computing Surveys, 41(3), 1-58.",
        "International Organization for Standardization. (2022). ISO/IEC 27001:2022 Information security, cybersecurity and privacy protection - Information security management systems - Requirements. ISO.",
        "Killourhy, K. S., & Maxion, R. A. (2009). Comparing anomaly-detection algorithms for keystroke dynamics. Proceedings of the IEEE/IFIP International Conference on Dependable Systems and Networks, 125-134.",
        "Monaco, J. V., Bakelman, N., Cha, S.-H., & Tappert, C. C. (2017). Developing a keystroke biometric system using key hold times. Pattern Recognition Letters, 92, 115-121.",
        "National Institute of Standards and Technology. (2025). Digital identity guidelines: Authentication and authenticator management (SP 800-63B-4). U.S. Department of Commerce.",
        "Rose, S., Borchert, O., Mitchell, S., & Connelly, S. (2020). Zero trust architecture (NIST Special Publication 800-207). National Institute of Standards and Technology.",
        "Teh, P. S., Teoh, A. B. J., & Yue, S. (2013). A survey of keystroke dynamics biometrics. The Scientific World Journal, 2013, 408280.",
    ]
    for ref in refs:
        p = para(doc, ref, indent=False)
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)


def structural_check(path):
    doc = Document(path)
    headers_empty = all(not "".join(p.text for p in section.header.paragraphs).strip() for section in doc.sections)
    footers_empty = all(not "".join(p.text for p in section.footer.paragraphs).strip() for section in doc.sections)
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
    comments = any("comments" in name for name in names)
    print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)} headers_empty={headers_empty} footers_empty={footers_empty} has_comments={comments}")
    assert headers_empty and footers_empty and not comments


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    doc = Document(TEMPLATE) if TEMPLATE.exists() else Document()
    clear_doc(doc)
    configure(doc)
    title_page(doc)
    chapter_four(doc)
    chapter_five(doc)
    doc.core_properties.title = "Zero Trust Network Access Control Thesis Chapters Four and Five"
    doc.core_properties.author = "Oso Akinyemi Seun"
    doc.core_properties.comments = ""
    doc.save(OUTPUT)
    structural_check(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
