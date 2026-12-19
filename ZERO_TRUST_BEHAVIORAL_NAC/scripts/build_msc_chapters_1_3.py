from pathlib import Path
import sys

RUNTIME = Path(__file__).resolve().parents[1] / ".tmp-docx-runtime"
sys.path.insert(0, str(RUNTIME))

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(r"C:\Users\PFG-ELECTRICAL-ENGR\Downloads\Akinyemi Msc Format.docx")
OUTPUT = ROOT / "deliverables" / "Zero_Trust_NAC_MSc_Chapters_1_to_3.docx"


def set_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def set_cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(text)
    set_font(run, 10, bold=bold)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def clear_document(doc):
    body = doc._element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    for section in doc.sections:
        for container in (section.header, section.footer):
            for paragraph in container.paragraphs:
                paragraph._element.getparent().remove(paragraph._element)
            container.add_paragraph()


def configure_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.first_line_indent = Inches(0.35)

    for name, size, before, after in [("Heading 1", 14, 14, 8), ("Heading 2", 12, 12, 6), ("Heading 3", 12, 10, 4)]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = None
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.keep_with_next = True

    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        section.header_distance = Inches(0)
        section.footer_distance = Inches(0)


def add_para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, italic=False):
    p = doc.add_paragraph(style="Normal")
    p.alignment = align
    p.paragraph_format.first_line_indent = Inches(0.35) if indent else Inches(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    set_font(run, 12, italic=italic)
    return p


def add_heading(doc, text, level=1, numbered=True):
    if level == 1:
        p = doc.add_paragraph(style="Heading 1")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if text.startswith("CHAPTER") else WD_ALIGN_PARAGRAPH.LEFT
    elif level == 2:
        p = doc.add_paragraph(style="Heading 2")
    else:
        p = doc.add_paragraph(style="Heading 3")
    p.paragraph_format.first_line_indent = Inches(0)
    run = p.add_run(text)
    set_font(run, 14 if level == 1 else 12, bold=True)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.18)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run("• " + item)
        set_font(run, 12)


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    header = table.rows[0]
    set_repeat_table_header(header)
    for i, value in enumerate(headers):
        set_cell_text(header.cells[i], value, bold=True)
        shade(header.cells[i], "D9EAF7")
        if widths:
            header.cells[i].width = Inches(widths[i])
    for row_values in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_values):
            set_cell_text(cells[i], value)
            if widths:
                cells[i].width = Inches(widths[i])
    doc.add_paragraph()
    return table


def add_title_page(doc):
    lines = [
        ("DEVELOPMENT OF A ZERO TRUST NETWORK ACCESS CONTROL SYSTEM USING MACHINE LEARNING BASED BEHAVIORAL AUTHENTICATION", True),
        ("", False),
        ("BY", True),
        ("", False),
        ("OSO AKINYEMI SEUN", True),
        ("25/68LM011", False),
        ("", False),
        ("A DISSERTATION SUBMITTED TO THE DEPARTMENT OF CYBERSECURITY, FACULTY OF COMMUNICATION, UNIVERSITY OF ILORIN, ILORIN, NIGERIA", False),
        ("", False),
        ("IN PARTIAL FULFILMENT OF THE REQUIREMENTS FOR THE AWARD OF THE DEGREE OF MASTER OF SCIENCE IN CYBERSECURITY", False),
        ("", False),
        ("NOVEMBER 2026", True),
    ]
    for text, bold in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(10 if text else 14)
        p.paragraph_format.line_spacing = 1.5
        r = p.add_run(text)
        set_font(r, 13 if text.startswith("DEVELOPMENT") else 12, bold=bold)
    doc.add_page_break()


def add_front_matter(doc):
    add_heading(doc, "CERTIFICATION")
    add_para(doc, "This dissertation titled Development of a Zero Trust Network Access Control System Using Machine Learning Based Behavioral Authentication was prepared by Oso Akinyemi Seun, Matriculation Number 25/68LM011, in the Department of Cybersecurity, Faculty of Communication, University of Ilorin. It is submitted in partial fulfilment of the requirements for the award of the Master of Science degree in Cybersecurity.", indent=False)
    add_para(doc, "______________________________                 __________________", indent=False)
    add_para(doc, "Dr Oloyode                                                     Date", indent=False)
    add_para(doc, "Supervisor", indent=False)
    doc.add_page_break()
    add_heading(doc, "DECLARATION")
    add_para(doc, "I declare that this dissertation is my original work and has not been submitted, wholly or partly, for the award of any degree in this or any other institution. All sources consulted have been acknowledged in the text and in the reference list.", indent=False)
    add_para(doc, "______________________________                 __________________", indent=False)
    add_para(doc, "Oso Akinyemi Seun                                           Date", indent=False)
    doc.add_page_break()
    add_heading(doc, "DEDICATION")
    add_para(doc, "This work is dedicated to everyone whose encouragement, discipline and support made this programme possible.", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    doc.add_page_break()
    add_heading(doc, "ACKNOWLEDGEMENTS")
    add_para(doc, "I am sincerely grateful to my supervisor, Dr Oloyode, for the guidance, patience and academic direction provided throughout this work. I also appreciate the lecturers and staff of the Department of Cybersecurity, Faculty of Communication, University of Ilorin, for the learning environment and support that made this research possible.", indent=False)
    add_para(doc, "I am thankful to my family, friends and colleagues for their encouragement and understanding. I also acknowledge the study participants who gave their time to the controlled data-collection process. Their participation was handled through pseudonymous accounts, informed consent and a privacy-limited portal.", indent=False)
    doc.add_page_break()
    add_heading(doc, "ABSTRACT")
    add_para(doc, "Network access control systems traditionally make a one-time decision at login and may continue to trust a session after the credential has been presented. This creates a gap when a valid account is used by an unauthorised person after initial authentication. This dissertation presents the design and implementation of a zero trust network access control prototype that combines multi-factor authentication, policy-based enforcement and machine-learning-based behavioural authentication. The system treats trust as a continuously reviewed decision rather than a permanent network privilege.", indent=False)
    add_para(doc, "The prototype is implemented as a controlled, local research environment. It uses an identity provider for password and time-based one-time-password authentication, a browser-based collector that transmits only numeric interaction aggregates, an API that records consent and enrolment state, and an enforcement path that fails closed when evidence is insufficient. The planned analytical component compares robust-distance, Isolation Forest and one-class support vector machine approaches using session-separated evaluation. The research protocol requires explicit consent, pseudonymous participant accounts, controlled tasks and collection across multiple days. At the time of this Chapters One to Three draft, the system has been implemented and early collection is underway; model-training and performance claims are intentionally reserved for the results stage. The study contributes a privacy-aware design for integrating behavioural evidence into a zero trust access-control decision without treating behavioural signals as a replacement for strong authentication.", indent=False)
    doc.add_page_break()


def chapter_one(doc):
    add_heading(doc, "CHAPTER ONE")
    add_heading(doc, "INTRODUCTION")
    add_heading(doc, "1.1 Background to the Study", 2)
    paras = [
        "Enterprise systems no longer operate inside a simple and defensible network perimeter. Cloud services, remote work, mobile endpoints and third-party integrations have moved important resources beyond the traditional local-area-network boundary. In response, zero trust reframes access control around the resource, identity, device and context of each request. NIST describes zero trust as an approach that removes implicit trust based solely on location or ownership and requires authentication and authorization before access to an enterprise resource is established (Rose, Borchert, Mitchell, & Connelly, 2020).",
        "Network access control is an important implementation point for this principle because it determines who may reach a protected service and under what conditions. Conventional NAC commonly uses credentials, network location, device posture and static rules. These controls remain necessary, but they provide only a point-in-time view of the person behind a session. A password may be shared, phished or used by an impostor after a legitimate user has authenticated. Multi-factor authentication strengthens the entry decision, yet it does not by itself establish that the same person remains in control of the session. NIST SP 800-63B therefore places strong emphasis on authenticator management and replay-resistant authentication, while zero trust architecture requires decisions to be continually informed by available evidence (NIST, 2025; Rose et al., 2020).",
        "Behavioural authentication offers one additional source of evidence. Rather than relying on what a user knows or possesses, it examines how the user interacts with an approved system. Typing rhythm, pointer movement, clicking, scrolling and navigation patterns can be summarized as behavioural features. These features are probabilistic rather than deterministic. A useful system must therefore interpret them as risk evidence, not as an infallible identity claim. The literature on keystroke dynamics shows both the promise of distinguishing users from timing patterns and the difficulty of comparing results across datasets, tasks and evaluation procedures (Killourhy & Maxion, 2009; Teh, Teoh, & Yue, 2013).",
        "A practical zero trust design should not respond to every behavioural deviation by permanently blocking a user. It should combine identity assurance, active consent, session state and behavioural evidence through a transparent policy. Low evidence should lead to a cautious state; stronger evidence of mismatch may require step-up authentication, restrict a protected resource or revoke a session. Such progressive enforcement is consistent with the resource-focused, least-privilege orientation of zero trust and reduces the risk of turning an imperfect behavioural model into an opaque gatekeeper.",
        "This study develops a zero trust network access control prototype with machine-learning-based behavioural authentication. The prototype combines multi-factor sign-in, pseudonymous study accounts, consent-gated browser collection, server-side session state, anomaly scoring and a fail-closed protected-resource path. It is designed as a research system rather than as a claim of production readiness. The study therefore gives equal attention to privacy, reproducibility, ethical collection and evaluation discipline."
    ]
    for p in paras: add_para(doc, p)

    add_heading(doc, "1.2 Statement of the Problem", 2)
    for p in [
        "Many access-control systems grant a session after verifying a password and, in some cases, a second factor. Once access has been granted, the system may have limited evidence that the active user remains the legitimate account holder. This weakness matters when credentials are compromised, shared or used after an unattended workstation is taken over. A network location, valid password or one successful multi-factor prompt should not be interpreted as permanent proof of identity.",
        "Existing behavioural-authentication research reports encouraging results, but several barriers limit direct operational adoption. First, published studies use different tasks, populations, feature sets and threat models, making reported error rates difficult to compare fairly (Killourhy & Maxion, 2009; Monaco, Bakelman, Cha, & Tappert, 2017). Second, behavioural data can be privacy-sensitive because detailed event streams may reveal content or activity beyond the stated purpose. Third, anomaly scores are often treated as if they were calibrated probabilities even when they are not. Finally, a prototype may appear successful in a laboratory while lacking controls for consent, role separation, session revocation, rate limiting, replay protection and auditability.",
        "The problem addressed by this research is therefore how to design and evaluate a privacy-aware zero trust NAC system that can use behavioural authentication as bounded, machine-learning-derived risk evidence while preserving strong authentication, explicit consent and fail-closed enforcement. The study does not assume that behavioural biometrics alone can authenticate a person. Instead, it investigates how behavioural evidence can be incorporated into a layered access-control decision."
    ]: add_para(doc, p)

    add_heading(doc, "1.3 Aim and Objectives of the Study", 2)
    add_para(doc, "The aim of this study is to develop a zero trust network access control system that uses machine-learning-based behavioural authentication to strengthen continuous access decisions.")
    add_para(doc, "The objectives are to:", indent=False)
    add_bullets(doc, [
        "design a zero trust NAC architecture that combines multi-factor authentication, policy enforcement, consent management and behavioural risk assessment;",
        "implement a privacy-limited behavioural collector that transmits aggregate interaction features without capturing typed content, passwords, one-time passwords or activity outside the approved portal;",
        "implement consent-gated participant enrolment, pseudonymous identities, session-state management, audit evidence and fail-closed protected-resource enforcement;",
        "develop candidate anomaly-detection models using robust-distance, Isolation Forest and one-class support vector machine approaches;",
        "evaluate candidate models with session-separated data partitions and appropriate authentication metrics; and",
        "analyse the operational, privacy and usability limitations of applying behavioural evidence within a zero trust access-control workflow."
    ])

    add_heading(doc, "1.4 Research Questions", 2)
    add_bullets(doc, [
        "How can multi-factor authentication, consent state and behavioural evidence be combined in a zero trust NAC decision?",
        "Which privacy-limited interaction features can be collected from an approved portal task without storing typed content or credentials?",
        "How do robust-distance, Isolation Forest and one-class support vector machine models compare when evaluated with session-separated behavioural data?",
        "How can behavioural risk be mapped to step-up, restriction and revocation actions without granting access when evidence is insufficient?",
        "What technical, ethical and operational limitations affect the use of behavioural authentication in a small controlled study?"
    ])

    add_heading(doc, "1.5 Scope of the Study", 2)
    for p in [
        "The study is limited to an application-layer prototype running in a controlled local environment. It models network access control through a protected web resource and an authorization enforcement path; it is not an Ethernet or Wi-Fi admission-control product. The participant portal collects only portal-scoped numeric aggregates associated with approved task interactions. It excludes keystroke values, free text, password fields, one-time-password fields, screenshots, raw pointer trajectories and activity outside the portal.",
        "The study uses a small, consented participant group and repeated sessions collected over multiple days. The sample is intended for prototype evaluation and methodological learning, not for a population-level claim of biometric accuracy. The study does not claim a production deployment, an enterprise penetration test, a universal threshold, or an empirical impostor-detection rate until the planned collection and evaluation are complete."
    ]: add_para(doc, p)

    add_heading(doc, "1.6 Significance of the Study", 2)
    for p in [
        "The study is significant because it demonstrates a practical way to move behavioural authentication from an isolated classifier toward a governed access-control workflow. The architecture keeps password and TOTP processing within the identity provider, treats consent as a server-recorded precondition for collection, and records only aggregate behavioural measures. These choices address a recurring problem in behavioural-biometric research: technical performance is often discussed without equal treatment of privacy, collection boundaries or enforcement consequences.",
        "For cybersecurity practice, the work provides an implementation pattern for using behavioural evidence as a risk signal alongside established controls. For researchers, it provides a reproducible collection and evaluation process that separates sessions during model development and avoids training on local synthetic demonstrations. For institutions, the design illustrates how a small research prototype can preserve pseudonymity, support consent withdrawal and fail closed when the system has inadequate evidence."
    ]: add_para(doc, p)

    add_heading(doc, "1.7 Overview of the Methodology", 2)
    add_para(doc, "The study follows a design-and-evaluation approach. First, requirements are derived from zero trust principles, digital-identity guidance and behavioural-biometrics literature. Second, a prototype is implemented with an identity provider, participant portal, API, policy components, protected resource and research database. Third, consented participants complete repeated, approved portal tasks. The system stores only numeric feature windows and bounded operational metadata. Candidate models are trained only when active consent, completed non-demo enrolment, sufficient usable windows and session-separated partitions are available. Candidate performance is evaluated before any model can be promoted for enforcement.")

    add_heading(doc, "1.8 Definition of Terms", 2)
    add_table(doc, ["Term", "Meaning in this study"], [
        ["Zero trust", "A security approach that grants no implicit trust based only on network location or prior access and evaluates access using available evidence."],
        ["Network access control", "A policy-driven mechanism that decides whether a subject may reach a protected resource."],
        ["Behavioural authentication", "Use of statistical patterns in approved user interactions as additional evidence about a session."],
        ["Enrolment", "The consent-gated process of collecting baseline behavioural windows for a pseudonymous participant."],
        ["Anomaly score", "A model-derived indication of how unusual a behavioural window is relative to learned baseline data; it is not automatically a probability."],
        ["Step-up authentication", "A request for renewed multi-factor authentication when policy requires higher assurance."],
    ], widths=[1.7, 4.8])

    add_heading(doc, "1.9 Organisation of the Dissertation", 2)
    add_para(doc, "Chapter One introduces the study, its problem, objectives, questions, scope and significance. Chapter Two reviews zero trust architecture, network access control, behavioural biometrics, anomaly detection, privacy and related empirical work. Chapter Three presents the research design, system architecture, collection protocol, feature schema, model-development plan, ethics and evaluation procedure. Subsequent chapters will present results, discussion and conclusions after the approved collection and analysis stages are complete.")

    add_heading(doc, "1.10 Theoretical Orientation of the Study", 2)
    for p in [
        "The study is guided by the idea that trust in a digital environment should be earned for a defined purpose and duration, rather than assumed because a request originates from a familiar device or network. In practical terms, this changes the question asked by an access-control system. Instead of asking only whether an account presented valid credentials at the beginning of a session, the system must also ask whether the current request remains consistent with the assurance and policy conditions attached to that session. This orientation follows the resource-centred model described in NIST SP 800-207, where access is evaluated in relation to a protected resource and the available evidence at the time of the request (Rose et al., 2020).",
        "Behavioural authentication fits this orientation when it is treated carefully. It does not establish identity in the same way as a cryptographic authenticator or a well-protected possession factor. Rather, it provides an estimate of whether current interaction is broadly consistent with a participant's earlier, consented observations. The estimate is uncertain because behaviour varies with fatigue, device characteristics, task demands, network conditions and ordinary changes in work habits. The system therefore uses behavioural evidence to inform risk handling, while MFA, session controls and explicit authorization remain the principal security controls.",
        "The study also draws on defence-in-depth reasoning. Credentials, MFA, consent state, validated session state, anomaly analysis and gateway enforcement each address a different failure mode. A strong password may be exposed; an MFA challenge may be completed before a session is left unattended; a behavioural score may be noisy; and an application may suffer a temporary dependency failure. Combining controls does not make any single one perfect, but it reduces the consequences of relying on only one kind of evidence. The design is deliberately conservative: missing or unapproved evidence cannot create an allow decision for the protected resource.",
        "A human-centred security principle is equally important. A system that silently collects detailed activity, mistakes normal variation for deception or makes irreversible decisions from an opaque score would be difficult to justify in a research setting. This study therefore limits collection to a stated portal task, excludes content and credentials, preserves a clear relationship between score and policy outcome, and keeps renewed MFA available as a higher-assurance response where the policy permits. The technical design is assessed not only by whether it runs, but also by whether its boundaries can be explained to participants and supervisors."
    ]: add_para(doc, p)

    add_heading(doc, "1.11 Expected Contribution of the Study", 2)
    for p in [
        "The expected contribution is an implemented and documented prototype that connects ideas that are often studied separately. Zero trust publications explain how to remove implicit trust and protect resources. Behavioural-biometrics studies explain how interaction features can be modelled. Authentication guidance explains how to manage passwords and authenticators. This dissertation brings those strands into one controlled workflow in which each control has a defined role and the behavioural model is prevented from bypassing consent or strong authentication.",
        "A second contribution is methodological. The study uses pseudonymous participant accounts, repeated sessions across multiple days, a fixed numeric feature schema and session-disjoint data partitions. These choices are intended to make the eventual analysis more credible than a design that mixes observations from the same short session across training and test sets. The methodology also distinguishes a candidate model from an approved enforcement model, so that the act of fitting an algorithm is not confused with evidence that the algorithm is safe to operationalise.",
        "A third contribution is practical reproducibility. The local environment, account-provisioning steps, consent-gated collection flow, data boundaries and verification checks are documented so that the work can be repeated on another controlled computer without copying live credentials or reusing participant data. In this sense, the dissertation contributes an implementation pattern as well as a proposed analytical comparison."
    ]: add_para(doc, p)

    add_heading(doc, "1.12 Chapter Summary", 2)
    add_para(doc, "This chapter has established the need for an access-control approach that does not treat a successful login as permanent proof of legitimate session use. It has defined the research problem as the controlled integration of behavioural risk evidence with zero trust NAC, MFA, consent and fail-closed enforcement. The next chapter examines the literature that supports, qualifies and challenges that integration.")


def chapter_two(doc):
    doc.add_page_break()
    add_heading(doc, "CHAPTER TWO")
    add_heading(doc, "LITERATURE REVIEW")
    add_heading(doc, "2.1 Introduction", 2)
    add_para(doc, "This chapter reviews the ideas that inform the proposed system: zero trust architecture, network access control, authentication assurance, behavioural biometrics, anomaly detection, privacy-preserving collection and evaluation. The review is deliberately critical. A behavioural model can add useful evidence, but it can also introduce error, privacy risk and unfairness if it is treated as a final authority. The design adopted in this study therefore uses behavioural evidence within a layered policy rather than as a replacement for multi-factor authentication.")

    add_heading(doc, "2.2 Zero Trust Architecture", 2)
    for p in [
        "Zero trust is frequently described as a departure from perimeter-based security. Its central proposition is not that every component is hostile, but that network location is insufficient evidence for trust. NIST SP 800-207 defines zero trust architecture as an enterprise approach that focuses on protecting resources and grants no implicit trust to a subject or asset merely because it is inside a network boundary (Rose et al., 2020). The model supports decisions based on identity, device posture, workload, request context and policy.",
        "A zero trust decision process normally includes a policy engine, a policy administrator and a policy enforcement point. The policy engine evaluates available information and decides whether access should be granted, denied or conditioned. The policy administrator establishes or terminates the access path, while the enforcement point applies the decision at the resource boundary. This separation is useful for behavioural authentication because an anomaly scorer need not directly control a network path. It can provide a bounded risk signal to the policy engine, which can combine it with stronger evidence such as multi-factor authentication and active consent.",
        "BeyondCorp popularised a similar enterprise idea: access should be based on knowledge of the user and device rather than on whether a request originated from a corporate network (Ward & Beyer, 2014). CISA's Zero Trust Maturity Model similarly frames identity, devices, networks, applications and data as interdependent pillars rather than isolated products (CISA, 2023). These models support the present study's emphasis on short-lived sessions, explicit policy state and resource-level enforcement."
    ]: add_para(doc, p)

    add_heading(doc, "2.3 Network Access Control and Continuous Trust", 2)
    for p in [
        "Traditional NAC solutions commonly evaluate device identity, user credentials, endpoint posture, VLAN assignment or access-control lists. Their strength is that they provide an operational enforcement point. Their limitation is that they may treat successful connection or login as a durable trust decision. A zero trust NAC design extends this role by re-evaluating access when relevant evidence changes. In this study, the enforcement path denies access by default when there is no valid session, no active consent, incomplete enrolment or inadequate behavioural evidence.",
        "Continuous trust should not be confused with continuous surveillance. The purpose of re-evaluation is to maintain appropriate assurance for a protected resource, not to collect every aspect of a person's activity. The collector designed for this study is restricted to a declared portal task and emits numeric aggregates. This choice follows the principle of data minimisation: the access-control decision should use the least amount of personal data consistent with its defined purpose (NIST, 2020).",
        "Authentication assurance also depends on sound protocol design. Password and TOTP factors are handled by the identity provider, while the application uses an authorization-code flow with PKCE to avoid receiving a user's password. PKCE was designed to reduce authorization-code interception risk in public clients (Sakimura, Bradley, Jones, de Medeiros, & Mortimore, 2015). This separation matters because a behavioural collector must never become a channel for secrets that belong to the authentication system."
    ]: add_para(doc, p)

    add_heading(doc, "2.4 Authentication, Multi Factor Authentication and Session Risk", 2)
    for p in [
        "Authentication establishes a level of confidence that a claimant controls an account or authenticator. NIST SP 800-63B distinguishes authentication requirements from broader authorization decisions and emphasises secure authenticator lifecycle management (NIST, 2025). Multi-factor authentication reduces exposure to a single compromised password by requiring independent evidence, such as a password and a time-based one-time password. However, MFA remains an event: it proves possession or control of factors at a particular time.",
        "Session risk arises when the conditions observed at login no longer hold. Examples include account sharing, an unattended session, a malicious insider using borrowed credentials or a successful attacker using stolen credentials after a user has signed in. Behavioural evidence can help surface inconsistency during the session, but it has false positives and false negatives. The appropriate system response is therefore graduated. A small anomaly should not be treated as proof of an attack; instead, it may retain a restrictive state or ask for step-up authentication. Stronger, corroborated evidence may justify restriction or revocation.",
        "This graduated view is related to risk-based authentication, where contextual evidence informs the required assurance level. It avoids a binary model in which every deviation causes denial and it preserves a clear human-security control: renewed MFA remains available before a severe action where policy permits."
    ]: add_para(doc, p)

    add_heading(doc, "2.5 Behavioural Biometrics and Continuous Authentication", 2)
    for p in [
        "Biometrics may be physiological, such as fingerprints or face images, or behavioural, such as typing rhythm, gait, mouse movement and touch gestures. Jain, Ross and Prabhakar (2004) describe biometric recognition as automated recognition of individuals based on behavioural or physiological characteristics. Behavioural modalities are attractive because they can be collected while a person performs an ordinary task, but their statistical nature makes them sensitive to task context, fatigue, device differences and changes in personal behaviour.",
        "Keystroke dynamics is among the most studied behavioural modalities. Early work showed that timing relationships between key events can contain discriminative information without storing the textual value of the key (Monrose & Rubin, 2000). Later work compared a broad set of anomaly-detection methods and demonstrated why common data, protocol and evaluation conditions are essential for fair comparison (Killourhy & Maxion, 2009). Teh et al. (2013) likewise review the progression from fixed-text to free-text methods and identify variability, data acquisition and usability as central challenges.",
        "Mouse and pointer dynamics provide complementary information. Velocity, acceleration, click duration, wheel movement and direction changes can be represented as numeric aggregates. Multimodal approaches can improve robustness because they reduce dependence on a single interaction type, but they also create more collection and privacy obligations. Surveys of continuous authentication repeatedly identify data quality, sensor or device heterogeneity, adversarial imitation and privacy as unresolved practical concerns (Stylios, Kokolakis, Thanou, & Chatzis, 2021; Baig, Eskeland, & Yang, 2023).",
        "The present study uses a constrained portal task instead of background monitoring. This makes the collection boundary visible to participants and prevents the system from observing other tabs or applications. The design chooses aggregate key-hold and key-interval measures, pointer velocity and acceleration, click duration, scroll magnitude, focus-loss count and navigation count. It intentionally excludes content, raw event streams and global activity."
    ]: add_para(doc, p)

    add_heading(doc, "2.6 Privacy, Consent and Ethical Considerations", 2)
    for p in [
        "Behavioural biometrics can create privacy risk even where the system does not store literal text. A detailed behavioural trace can reveal routine, preference, device use or other sensitive inferences. Ratha, Connell and Bolle (2001) argue that biometric systems need explicit attention to security and privacy because biometric templates are not easily replaced once compromised. Continuous-authentication research similarly identifies the tension between stronger assurance and the collection of sensitive interaction information (Baig et al., 2023).",
        "The proposed system applies purpose limitation and data minimisation in several ways. Participants are assigned pseudonymous study accounts; passwords and TOTP codes are processed by the identity provider and excluded from collection; the task input is explicitly limited to non-sensitive practice text; and the API accepts a fixed schema of numeric features rather than arbitrary browser event payloads. Consent is active before collection begins and withdrawal stops future collection. These controls do not eliminate all risk, but they make the boundary auditable and reduce unnecessary exposure.",
        "Ethical deployment also requires honest reporting. A small study cannot establish universal biometric accuracy. The project therefore avoids claiming that a model is accurate until it is trained on consent-eligible data and evaluated with held-out, session-separated observations. This distinction is especially important where behavioural scores could affect access to a protected resource."
    ]: add_para(doc, p)

    add_heading(doc, "2.7 Anomaly Detection for Behavioural Authentication", 2)
    for p in [
        "In behavioural authentication, a model is often trained primarily on genuine-user observations and asked to identify unusual future observations. This is a novelty or anomaly-detection problem. Chandola, Banerjee and Kumar (2009) classify anomaly-detection methods according to statistical, proximity, density, clustering, classification and information-theoretic approaches. The choice of method should reflect the data volume, dimensionality, availability of impostor labels and the operational meaning of an alert.",
        "A robust-distance baseline provides a transparent point of comparison. It estimates a centre and scale for genuine observations and measures how far a new feature vector lies from that baseline. Its strength is interpretability; its weakness is that a simple distance may not capture complex distributions. Robust scaling is useful because behavioural data can contain outliers caused by interruptions, unusual devices or incomplete interactions.",
        "One-class support vector machines estimate a boundary around data regarded as normal. Schölkopf et al. (2001) formulate the problem as estimating support for a high-dimensional distribution, providing a principled approach where negative examples are scarce. The method can represent non-linear boundaries through kernels, but its sensitivity to feature scaling and hyperparameters means that validation must be carefully separated from training data.",
        "Isolation Forest uses random partitioning to isolate observations; points that are isolated in fewer splits are treated as more anomalous (Liu, Ting, & Zhou, 2012). Its appeal is computational efficiency and its ability to work without an explicit density estimate. However, an Isolation Forest score is not a calibrated probability of imposture. It must be interpreted through a policy and evaluated against a realistic protocol rather than mapped directly to an access decision.",
        "The study therefore treats all three approaches as candidate models. They are compared on the same feature schema and session-disjoint data partitions. A candidate model may remain unpromoted if the evidence is insufficient, if evaluation is incomplete or if its threshold would create unacceptable error behaviour."
    ]: add_para(doc, p)

    add_heading(doc, "2.8 Evaluation of Behavioural Authentication", 2)
    for p in [
        "Authentication evaluation should report more than accuracy. In an imbalanced setting, a model can appear accurate by favouring the majority class. Fawcett (2006) explains why receiver operating characteristic analysis is valuable for understanding sensitivity and false-positive trade-offs. In behavioural authentication, relevant measures can include false acceptance rate, false rejection rate, equal error rate, area under the ROC curve, detection coverage and operational challenge or restriction rates.",
        "Evaluation must also prevent leakage. If observations from the same session appear in both the training and test sets, the model may learn session-specific artefacts rather than stable behavioural characteristics. The present study uses session-grouped partitions so that complete sessions, rather than random individual windows, are assigned to training, validation or test partitions. This is a stricter and more credible protocol for a repeated-session study.",
        "An additional limitation is that genuine-only data cannot establish a conventional impostor-detection rate. It can support analysis of score distributions and coverage, but it cannot justify a claim about false acceptance against real impostors. The study will therefore distinguish genuine-only evidence from any approved supervised sandbox exercise designed to generate labelled impostor attempts without requesting real passwords."
    ]: add_para(doc, p)

    add_heading(doc, "2.9 Review of Related Work", 2)
    add_table(doc, ["Study", "Focus", "Contribution and limitation relevant to this study"], [
        ["Monrose and Rubin (2000)", "Keystroke timing", "Established that typing timing can support authentication without storing text; focused on password typing rather than an integrated zero trust workflow."],
        ["Killourhy and Maxion (2009)", "Anomaly detectors for keystrokes", "Provided repeatable comparison conditions; highlights that inconsistent protocols make accuracy claims unreliable."],
        ["Schölkopf et al. (2001)", "One-class learning", "Provides the basis for learning a normal-data boundary when negative examples are limited."],
        ["Liu et al. (2012)", "Isolation Forest", "Provides an efficient anomaly method; its output still needs policy and calibration before access control."],
        ["Stylios et al. (2021)", "Mobile behavioural biometrics survey", "Identifies modality, usability and attack challenges; much evidence is mobile-specific."],
        ["Baig et al. (2023)", "Privacy-preserving continuous authentication", "Centres privacy in continuous authentication; supports the need for minimised feature collection."],
        ["Rose et al. (2020)", "Zero trust architecture", "Defines a resource-focused architecture; does not prescribe a behavioural-biometric collector or model."],
    ], widths=[1.5, 1.5, 3.5])

    add_heading(doc, "2.10 Research Gap", 2)
    for p in [
        "The literature establishes the separate value of zero trust, multi-factor authentication, behavioural biometrics and anomaly detection. The gap lies in bringing these elements together in a small, auditable and privacy-aware prototype. Many behavioural-authentication studies emphasise classification performance but do not show how consent, identity-provider boundaries, session revocation, policy states and protected-resource enforcement should work together. Conversely, zero trust guidance identifies continuous evaluation as a principle but does not prescribe a privacy-minimised behavioural collection and evaluation process.",
        "This study addresses that gap by designing behavioural authentication as one bounded evidence source in a zero trust NAC workflow. It combines explicit consent, pseudonymous accounts, multi-factor authentication, fixed numeric feature schemas, session-grouped evaluation, model-lifecycle safeguards and fail-closed enforcement. The contribution is not a claim that behavioural biometrics eliminates credential risk. It is a reproducible method for evaluating whether behavioural evidence can strengthen a layered access decision under stated limitations."
    ]: add_para(doc, p)

    add_heading(doc, "2.11 Conceptual Framework", 2)
    add_para(doc, "The conceptual framework treats access control as a sequence of evidence and policy decisions. Identity-provider authentication establishes initial assurance. Active consent authorizes the defined research collection. The approved portal task produces a privacy-limited feature window. A candidate anomaly model, once eligible and evaluated, produces a score. A policy component combines score, session state, authentication strength, role and consent state to select an action: permit, require step-up, restrict or revoke. The enforcement component applies the decision to the protected resource. Audit evidence records the decision context without storing tokens, typed text or raw interaction traces.")
    add_para(doc, "The framework assumes that no single layer is sufficient. A valid TOTP does not make behavioural evidence unnecessary; an ordinary behavioural score does not replace multi-factor authentication; and an anomaly score does not bypass explicit policy. The architecture is therefore designed for defence in depth and for safe failure when required evidence is unavailable.")

    add_heading(doc, "2.12 Behavioural Variability, Data Quality and Concept Drift", 2)
    for p in [
        "An important caution in behavioural-authentication research is that a person's normal behaviour is not fixed. Typing timing can change with keyboard type, browser latency, injury, stress, fatigue, task familiarity and the amount of text being entered. Pointer behaviour can change with a mouse, touchpad, screen size or physical workspace. A model that appears accurate in a short, highly controlled capture may therefore perform differently when the task or environment changes. This is one reason why the present study uses a constrained task and describes its findings as task-specific rather than as a universal biometric property.",
        "Data quality is closely related to this issue. A short period of interaction may not contain enough key, pointer, click or scroll events to form a stable summary. A window may also be interrupted when the page loses focus or the participant leaves the approved task. Rather than forcing every observation into a model, sound practice is to record quality indicators, apply stated eligibility rules and retain a traceable distinction between accepted and excluded observations. These controls make a later result easier to interpret because the reader can see what entered the analysis and why.",
        "Concept drift is the longer-term version of ordinary variability. A model can become less representative as a user changes device, work pattern, accessibility setting or interaction habit. The anomaly-detection literature identifies changing data distributions as a central practical difficulty because a score is meaningful only relative to the data on which the model was fitted (Chandola, Banerjee, & Kumar, 2009). For that reason, this project does not present one baseline as permanent. Any later recalibration or retraining would require renewed governance, eligibility checks and evaluation rather than an automatic overwrite of the prior model.",
        "The collection schedule therefore has analytical value beyond simply increasing the number of records. Repeated sessions on different days give the study an opportunity to observe ordinary between-session variation. The approach cannot remove the limits of a small sample, but it avoids the weaker assumption that many windows created in one sitting are equivalent to many independent sessions."
    ]: add_para(doc, p)

    add_heading(doc, "2.13 Interpretation of Models and Access Decisions", 2)
    for p in [
        "A recurrent problem in applied machine learning is the movement from a numerical score to a consequential decision. Isolation Forest and one-class SVM can identify observations that are unusual relative to a training set, but their raw outputs are not direct probabilities that a user is an impostor. Schölkopf et al. (2001) describe one-class learning as support estimation, while Liu, Ting, and Zhou (2012) describe isolation as a mechanism for identifying unusual points. Neither formulation removes the need for validation, threshold selection and a policy that accounts for the cost of error.",
        "In an access-control setting, false rejection can interrupt a legitimate participant, whereas false acceptance can expose a protected resource. Those outcomes are not interchangeable, and a single accuracy figure can hide their difference. Fawcett (2006) explains why threshold-dependent measures and ROC analysis are useful for understanding the trade-off between true and false positive rates. Sokolova and Lapalme (2009) similarly caution that performance measures must be interpreted in relation to the task and class distribution. The present study therefore plans to report the data partitions, scoring distributions and decision thresholds instead of relying on an isolated percentage.",
        "The policy mapping used in this research reflects that interpretation. A low-confidence or incomplete-evidence condition does not become an automatic claim that a participant is malicious. It leads to a safe, limited state. Increasingly unusual evidence may trigger a request for renewed MFA, a restriction of the protected resource or a session revocation, depending on the approved threshold and context. This is a more defensible design than allowing a machine-learning score to become the sole decision maker."
    ]: add_para(doc, p)

    add_heading(doc, "2.14 Synthesis of the Literature and Chapter Summary", 2)
    for p in [
        "The reviewed literature supports four conclusions that shape this dissertation. First, zero trust requires decisions to be attached to protected resources and current evidence, rather than to network location alone. Second, MFA improves initial assurance but does not settle every question about a continuing session. Third, behavioural biometrics can provide useful additional evidence, but its quality, privacy impact and error behaviour depend heavily on the collection task and evaluation design. Fourth, anomaly-detection output needs a governed interpretation before it can affect access.",
        "The proposed system responds to these conclusions by keeping behavioural collection narrow, making consent explicit, separating authentication from behavioural processing, partitioning data by session and enforcing policy through a fail-closed resource path. The literature therefore does not justify an unrestricted behavioural surveillance system. It justifies a carefully bounded experiment in which the technical and ethical limits are visible. Chapter Three translates this synthesis into the research design and implementation procedure."
    ]: add_para(doc, p)


def chapter_three(doc):
    doc.add_page_break()
    add_heading(doc, "CHAPTER THREE")
    add_heading(doc, "RESEARCH METHODOLOGY")
    add_heading(doc, "3.1 Introduction", 2)
    add_para(doc, "This chapter describes the research design, implementation environment, participant protocol, data boundaries, feature schema, machine-learning plan and evaluation procedure. The methodology is designed to make the system testable without overstating what early data can show. It separates engineering verification from empirical findings and prevents synthetic local-demo observations from entering the research training pipeline.")

    add_heading(doc, "3.2 Research Design", 2)
    add_para(doc, "The study adopts a design science and experimental evaluation approach. The design-science component develops an artefact: a zero trust NAC prototype with behavioural authentication. The experimental component evaluates candidate behavioural models using data collected through a controlled, consented protocol. This combination is appropriate because the research question concerns both the construction of an access-control mechanism and the evidence required to assess it.")
    add_para(doc, "The work proceeds through requirements analysis, architecture design, implementation, controlled enrolment, repeated data collection, candidate-model training, held-out evaluation and policy analysis. Implementation evidence, such as an API health check or a protected-resource denial, is treated as evidence that a control path exists. It is not treated as evidence of behavioural-model accuracy.")

    add_heading(doc, "3.3 Study Environment and System Architecture", 2)
    add_para(doc, "The study environment is a loopback-only Docker Compose deployment. It is separated from the project’s synthetic local demonstration environment through a distinct Compose project, database, Keycloak realm, runtime secrets and volumes. The participant portal is available only at a local loopback address during supervised sessions. This boundary prevents unapproved network exposure and avoids mixing synthetic demonstrations with research observations.")
    add_table(doc, ["Component", "Role in the study", "Security or privacy control"], [
        ["Identity provider", "Performs password and TOTP authentication and issues OIDC identity assertions.", "Passwords and TOTP values do not enter the research API or collector."],
        ["Participant portal", "Presents consent, enrolment and the approved task.", "Collects only portal-scoped numeric aggregates after active consent."],
        ["Research API", "Records consent, sessions, enrolment, windows, audit events and model lifecycle.", "Validates fixed schemas, CSRF protection, replay identifiers and rate limits."],
        ["Policy and authorization path", "Maps trusted server-side context to access action.", "Fails closed for missing session, inactive consent, insufficient evidence or revoked state."],
        ["Protected resource", "Represents the resource under access control.", "Has no public host port; access is mediated by the authorization path."],
        ["Database and model storage", "Stores pseudonymous operational records and approved artifacts.", "Separated research volumes and local-only runtime secrets."],
    ], widths=[1.4, 2.8, 2.3])

    add_heading(doc, "3.4 Participants and Ethical Procedure", 2)
    for p in [
        "The controlled study is designed for five pseudonymous participants, identified in system records as P01 to P05. The participant pseudonym is not the person’s name and the identity mapping is not stored in the software repository. Before any behavioural collection, each participant receives the approved participant-information and consent materials, completes first-access password and TOTP setup, and records active in-application consent.",
        "Participation is voluntary. Collection occurs only in the approved portal task. Participants are instructed not to enter passwords, TOTP codes, personal identifiers, sensitive messages or copied work content into the task field. Withdrawal is available through the portal and stops new behavioural collection. The study runbook further requires operators to preserve audit evidence and follow institutional procedures if a security incident or withdrawal request occurs.",
        "The collection plan targets six to eight sessions of approximately 10 to 15 minutes per participant across multiple days. This temporal separation is important because it allows session-level variation to be represented and supports session-disjoint evaluation. The initial implementation requires an active consent record and a completed non-demo enrolment before candidate training is considered."
    ]: add_para(doc, p)

    add_heading(doc, "3.5 Participant Flow", 2)
    add_bullets(doc, [
        "The participant receives the approved information and provides consent through the approved process.",
        "The participant signs in through the identity provider, replaces the temporary password and enrolls a personal TOTP authenticator.",
        "The participant records active in-application consent before collection begins.",
        "The participant starts consent-gated enrolment, which registers only a privacy-limited browser context.",
        "During an approved session, the participant performs the non-sensitive portal task and submits a behavioural observation window.",
        "The participant signs out at the end of the session. The next session is scheduled on another approved collection day."
    ])

    add_heading(doc, "3.6 Data Collection and Feature Schema", 2)
    add_para(doc, "The collector is implemented within the approved portal task. It listens only for interactions in the designated input area and does not transmit key values, typed content, raw pointer paths, screenshots or events from outside the portal. The client transforms approved interactions into a fixed feature schema and submits the aggregate window with a unique event identifier, timestamp, window duration, task type, counts and quality flags. The server rejects unknown fields and duplicate event identifiers.")
    add_table(doc, ["Feature group", "Examples", "Purpose"], [
        ["Keystroke timing", "Mean key-hold duration; mean key interval", "Captures rhythm without recording the character values."],
        ["Pointer dynamics", "Mean pointer velocity; mean acceleration; direction-change rate", "Captures aggregate interaction movement within the approved task."],
        ["Click and scroll", "Mean click duration; wheel magnitude", "Captures broad interaction tempo and input style."],
        ["Session quality", "Focus-loss count; navigation count; event counts; quality flags", "Identifies insufficient or interrupted observations and supports quality control."],
    ], widths=[1.4, 2.8, 2.3])
    add_para(doc, "A submitted window is marked as usable only when it satisfies the schema and quality conditions. Observations with too few events, loss of focus or invalid timing are retained only according to the protocol and are excluded from eligibility where appropriate. A Redis-backed per-session sliding-window limit constrains the rate of behavioural submissions, and the service fails closed if the rate-limit dependency is unavailable.")

    add_heading(doc, "3.7 Enrolment and Data Quality", 2)
    add_para(doc, "Enrolment establishes a baseline collection run after active consent. Each accepted, quality-suitable window increases the usable-window count for that run. The implementation requires at least five usable windows before the run is marked complete. This threshold is a technical minimum for the prototype, not a claim that five windows are sufficient for all users or all environments. The broader collection plan uses repeated sessions to reduce the risk of basing a model on a single short interaction period.")
    add_para(doc, "The system records whether an observation belongs to a local demonstration or a non-demo research environment. Local synthetic and non-research observations are excluded from research model training by server-side safeguards. This protects against an easy but invalid shortcut: reporting a model trained on functional-test data as if it had been trained on consented participant data.")

    add_heading(doc, "3.8 Candidate Model Development", 2)
    add_para(doc, "Three model families are planned: a robust-distance baseline, Isolation Forest and one-class support vector machine. The baseline gives a transparent reference for distance from a participant’s feature centre. Isolation Forest provides an isolation-based anomaly score, while the one-class support vector machine provides a support-estimation boundary. A robust scaler is fitted on the training partition only to prevent information from validation or test sessions influencing preprocessing.")
    add_table(doc, ["Candidate", "Strength", "Main control in this study"], [
        ["Robust distance", "Simple and interpretable baseline.", "Median and robust scale are fitted on training sessions only."],
        ["Isolation Forest", "Can isolate unusual observations without an explicit density estimate.", "Score is treated as risk evidence, not a probability of imposture."],
        ["One-class SVM", "Can represent a flexible boundary around normal observations.", "Scaling and hyperparameters are selected without test-session leakage."],
    ], widths=[1.5, 2.6, 2.4])
    add_para(doc, "A candidate is not automatically made active after fitting. The implementation requires active research consent, a completed non-demo enrolment, multiple distinct sessions and enough non-synthetic usable windows in the training partition. The candidate must then be evaluated on server-recorded validation and test sessions before it can be considered for promotion. Until these conditions are met, the system remains in an insufficient-evidence posture.")

    add_heading(doc, "3.9 Evaluation Procedure", 2)
    for p in [
        "The unit of partitioning is the session, not the individual window. All windows from one session are assigned to one partition only. This prevents the same session’s interaction pattern from appearing in both training and test data. The evaluation plan reports the number of sessions and windows in each partition, score distributions, coverage and authentication-relevant error measures where labelled data are available.",
        "For genuine-only data, the evaluation will not invent impostor metrics. It will report what the data can support: training eligibility, score distributions, stability across sessions and the proportion of windows requiring insufficient-evidence handling. If the approved protocol includes a supervised sandbox exercise with designated non-participant test accounts, labelled attempts may support false acceptance, false rejection, ROC and threshold analyses. Actual participant passwords are never requested, exposed or reused for this purpose.",
        "Thresholds are selected through validation data and are constrained to preserve a graduated response order: challenge threshold, restriction threshold and revocation threshold. Promotion records include a validation manifest so that the decision can be traced to the eligible data and procedure used."
    ]: add_para(doc, p)

    add_heading(doc, "3.10 Policy Enforcement", 2)
    add_para(doc, "The policy layer evaluates role, active consent, authentication strength, enrolment state, session state and available risk evidence. A request without a valid server session is denied. A session without active consent cannot continue behavioural collection. A session with incomplete enrolment or no approved model is restricted from the protected resource. Where a model is active, the policy can retain access, request step-up authentication, restrict access or revoke the session according to the approved thresholds and context.")
    add_para(doc, "The design deliberately fails closed. If a protected-resource request cannot be evaluated because a session is missing, revoked, expired or insufficiently evidenced, the authorization path denies the request. This approach is preferable to treating a technical failure as proof that a session is low risk. Audit events retain decision context without storing authorization codes, identity tokens, passwords, TOTP values or raw behaviour streams.")

    add_heading(doc, "3.11 Reliability, Validity and Limitations", 2)
    add_para(doc, "Reliability is strengthened through a fixed feature schema, server-side validation, unique event identifiers, rate limits, pseudonymous accounts and documented repeatable setup scripts. Internal validity is improved by session-disjoint model partitioning and by excluding local synthetic data. Construct validity remains limited by the constrained portal task: the collected features represent behaviour in that task, not every aspect of a person's natural computer use.")
    add_para(doc, "External validity is limited by the small sample, the local supervised environment and the selected task. The study does not generalize its eventual model performance to other organisations, devices, cultures or network environments. Behaviour can change over time, and a model may require recalibration or retraining under an approved governance process. These limitations are reported as part of the research rather than hidden by a single summary accuracy value.")

    add_heading(doc, "3.12 Data Management and Security", 2)
    add_para(doc, "Runtime secrets, temporary credentials and the research database are kept outside version control. The research environment uses separate Docker volumes from the local functional demonstration. The portal is loopback-bound and is not exposed to the local network or public internet. Operational records use pseudonyms; the repository does not store names, signed consent forms, passwords, TOTP seeds, raw typed text or raw movement traces. Retention, withdrawal and incident actions are handled according to the approved institutional procedure.")

    add_heading(doc, "3.13 Implementation Procedure", 2)
    for p in [
        "Implementation began with a separation requirement: research collection had to be technically distinct from the project's functional demonstration environment. Separate runtime configuration, persistent volumes, database records and identity-realm settings were used so that locally generated test observations could not be mistaken for consented study data. The portal was then bound only to the loopback interface. This provided a controlled setting in which the collection flow could be verified without publishing it to the local network or the internet.",
        "The identity and portal flow was implemented next. The identity provider handles password replacement and time-based one-time-password enrolment. The participant application begins a standards-based sign-in flow and receives only the identity context needed for its server-managed session. Within the portal, consent is presented and recorded before enrolment and collection routes become available. This order is important because it makes the collector unavailable by policy rather than relying on an informal instruction not to use it before consent.",
        "The behavioural collector and API were then constrained to a fixed schema. The browser summarizes approved interaction events locally and submits an aggregate record with a unique identifier. The API validates the schema, checks the session and consent state, rejects duplicate identifiers and records quality information. Each successful non-synthetic, quality-suitable record can contribute to the relevant enrolment count. The design does not inspect the typed value used during the approved task, because the analytical purpose is interaction timing and aggregate movement rather than language or content analysis.",
        "Finally, the enforcement and audit path was connected. A protected service is placed behind an authorization decision point that obtains trusted server-side context rather than accepting a client-provided claim of risk. The decision is recorded as an operational audit event, and the resource remains inaccessible when the needed state cannot be verified. This implementation sequence makes it possible to test the boundaries of the system before any model is fitted."
    ]: add_para(doc, p)

    add_heading(doc, "3.14 Data Analysis and Reporting Plan", 2)
    for p in [
        "After the approved collection threshold is met, the analysis will begin with descriptive checks rather than immediate model fitting. The number of participants, sessions, submitted windows, usable windows and excluded windows will be reported for each pseudonymous participant and for the dataset as a whole. The reasons for exclusion will be summarised from the recorded quality indicators. These checks are necessary because a result based on a small or uneven set of sessions can be misleading even if the training code runs without error.",
        "Eligible windows will be grouped by complete session before partitioning. A deterministic split will allocate separate sessions to training, validation and test roles, with no session appearing in more than one partition. Scaling parameters and model fitting will use the training partition only. Candidate model settings will be selected using validation evidence, while the held-out test partition will remain separate until the candidate procedure is fixed. This order addresses information leakage, which is a common source of overly optimistic machine-learning results.",
        "The report will distinguish descriptive statistics, model scores and policy outcomes. For genuine-only observations, the analysis can describe score distributions, variability across sessions, coverage and the number of decisions that remain in an insufficient-evidence state. It cannot honestly estimate an impostor-detection rate without approved, labelled impostor attempts. If a separately approved sandbox exercise supplies such labelled attempts, false acceptance, false rejection, ROC behaviour and threshold trade-offs can be reported with the relevant sample sizes and limitations.",
        "No aggregate result will be used to claim that a participant has a fixed behavioural identity or that the system can identify people outside the study context. The unit of interpretation is the behaviour observed in the stated portal task under the stated protocol. This language keeps the final findings aligned with the evidence the study is designed to collect."
    ]: add_para(doc, p)

    add_heading(doc, "3.15 Threats to Validity and Mitigation", 2)
    for p in [
        "Several threats to validity are recognised in advance. A participant may behave differently because the task is artificial or because they know that interaction is being studied. Hardware and browser differences can affect timing measures. A small number of participants limits statistical power and reduces the confidence with which findings can be generalised. The design does not remove these threats, but it makes them visible and limits claims to the controlled prototype setting.",
        "The principal mitigation for information leakage is session-disjoint splitting. The principal mitigation for privacy risk is collection minimisation: no typed characters, passwords, one-time-password values, screenshots or out-of-portal activity are submitted. The principal mitigation for technical contamination is the separation of the research environment from synthetic demonstration data. The principal mitigation for access-control error is progressive response and fail-closed enforcement, supported by a distinct approval step before any candidate model is allowed to influence protected access.",
        "Reproducibility is addressed through versioned source code, declared dependencies, environment scripts, fixed feature names, documented verification steps and an audit trail of collection milestones. Reproducibility does not mean that another computer will produce identical behavioural scores, because human interaction and hardware conditions differ. It means that another researcher can inspect the same method, rebuild the bounded environment and understand the conditions under which evidence was collected and analysed."
    ]: add_para(doc, p)

    add_heading(doc, "3.16 Chapter Summary", 2)
    add_para(doc, "This chapter has described a controlled methodology for developing and evaluating a zero trust NAC prototype with behavioural authentication. It specifies consent, pseudonymity, a restricted collection surface, fixed aggregate features, model safeguards, session-separated evaluation and fail-closed enforcement. The next stage of the study is continued multi-day collection, followed by candidate training and empirical evaluation. Results will be reported only after the stated eligibility and evaluation conditions have been met.")


def references(doc):
    doc.add_page_break()
    add_heading(doc, "REFERENCES")
    refs = [
        "Baig, A. F., Eskeland, S., & Yang, B. (2023). Privacy-preserving continuous authentication using behavioral biometrics. International Journal of Information Security, 22, 1833-1847. https://doi.org/10.1007/s10207-023-00721-y",
        "Bonneau, J., Herley, C., van Oorschot, P. C., & Stajano, F. (2012). The quest to replace passwords: A framework for comparative evaluation of web authentication schemes. Proceedings of the IEEE Symposium on Security and Privacy, 553-567. https://doi.org/10.1109/SP.2012.44",
        "Chandola, V., Banerjee, A., & Kumar, V. (2009). Anomaly detection: A survey. ACM Computing Surveys, 41(3), Article 15. https://doi.org/10.1145/1541880.1541882",
        "Cybersecurity and Infrastructure Security Agency. (2023). Zero trust maturity model, version 2.0. https://www.cisa.gov/resources-tools/resources/zero-trust-maturity-model",
        "Fawcett, T. (2006). An introduction to ROC analysis. Pattern Recognition Letters, 27(8), 861-874. https://doi.org/10.1016/j.patrec.2005.10.010",
        "Giot, R., El-Abed, M., & Rosenberger, C. (2009). Keystroke dynamics with low constraints SVM based passphrase enrollment. Proceedings of the IEEE International Conference on Biometrics, 1-6.",
        "Hardt, D. (2012). The OAuth 2.0 authorization framework (RFC 6749). Internet Engineering Task Force. https://doi.org/10.17487/RFC6749",
        "Jain, A. K., Ross, A., & Prabhakar, S. (2004). An introduction to biometric recognition. IEEE Transactions on Circuits and Systems for Video Technology, 14(1), 4-20. https://doi.org/10.1109/TCSVT.2003.818349",
        "Killourhy, K. S., & Maxion, R. A. (2009). Comparing anomaly-detection algorithms for keystroke dynamics. Proceedings of the IEEE/IFIP International Conference on Dependable Systems and Networks, 125-134. https://doi.org/10.1109/DSN.2009.5270346",
        "Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2012). Isolation-based anomaly detection. ACM Transactions on Knowledge Discovery from Data, 6(1), Article 3. https://doi.org/10.1145/2133360.2133363",
        "Monaco, J. V., Bakelman, N., Cha, S.-H., & Tappert, C. C. (2017). Developing a keystroke biometric system using a multi-classifier approach. Proceedings of the International Conference on Biometrics Theory, Applications and Systems, 1-6.",
        "Monrose, F., & Rubin, A. D. (2000). Keystroke dynamics as a biometric for authentication. Future Generation Computer Systems, 16(4), 351-359. https://doi.org/10.1016/S0167-739X(99)00059-X",
        "National Institute of Standards and Technology. (2020). NIST privacy framework: A tool for improving privacy through enterprise risk management (NIST CSWP 01162020).",
        "National Institute of Standards and Technology. (2025). Digital identity guidelines: Authentication and authenticator management (NIST SP 800-63B-4). https://doi.org/10.6028/NIST.SP.800-63b",
        "Open Web Application Security Project. (2023). Authentication cheat sheet. https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html",
        "Ratha, N. K., Connell, J. H., & Bolle, R. M. (2001). Enhancing security and privacy in biometrics-based authentication systems. IBM Systems Journal, 40(3), 614-634. https://doi.org/10.1147/sj.403.0614",
        "Rose, S., Borchert, O., Mitchell, S., & Connelly, S. (2020). Zero trust architecture (NIST SP 800-207). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-207",
        "Sakimura, N., Bradley, J., Jones, M., de Medeiros, B., & Mortimore, C. (2015). Proof key for code exchange by OAuth public clients (RFC 7636). Internet Engineering Task Force. https://doi.org/10.17487/RFC7636",
        "Schölkopf, B., Platt, J. C., Shawe-Taylor, J., Smola, A. J., & Williamson, R. C. (2001). Estimating the support of a high-dimensional distribution. Neural Computation, 13(7), 1443-1471. https://doi.org/10.1162/089976601750264965",
        "Sokolova, M., & Lapalme, G. (2009). A systematic analysis of performance measures for classification tasks. Information Processing and Management, 45(4), 427-437. https://doi.org/10.1016/j.ipm.2009.03.002",
        "Stylios, I., Kokolakis, S., Thanou, O., & Chatzis, S. (2021). Behavioral biometrics and continuous user authentication on mobile devices: A survey. Information Fusion, 66, 76-99. https://doi.org/10.1016/j.inffus.2020.08.021",
        "Teh, P. S., Teoh, A. B. J., & Yue, S. (2013). A survey of keystroke dynamics biometrics. The Scientific World Journal, 2013, Article 408280. https://doi.org/10.1155/2013/408280",
        "Ward, R., & Beyer, B. (2014). BeyondCorp: A new approach to enterprise security. ;login:, 39(6), 6-11.",
    ]
    for reference in refs:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(reference)
        set_font(r, 12)


def main():
    if not TEMPLATE.exists():
        raise FileNotFoundError(TEMPLATE)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document(TEMPLATE)
    clear_document(doc)
    configure_styles(doc)
    add_title_page(doc)
    add_front_matter(doc)
    chapter_one(doc)
    chapter_two(doc)
    chapter_three(doc)
    references(doc)
    doc.core_properties.title = "Development of a Zero Trust Network Access Control System Using Machine Learning Based Behavioral Authentication"
    doc.core_properties.author = "Oso Akinyemi Seun"
    doc.core_properties.subject = "MSc Cybersecurity Dissertation Chapters One to Three"
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
