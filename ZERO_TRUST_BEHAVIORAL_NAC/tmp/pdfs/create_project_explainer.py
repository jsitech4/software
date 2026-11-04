from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate, Frame, KeepTogether, PageBreak, Paragraph, Spacer,
    Table, TableStyle, PageTemplate, Flowable,
)

OUT = Path("output/pdf/zero_trust_behavioral_nac_project_explainer.pdf")
PAGE_W, PAGE_H = A4
NAVY = colors.HexColor("#0F172A")
PANEL = colors.HexColor("#17243A")
SLATE = colors.HexColor("#38516F")
MINT = colors.HexColor("#67D5B5")
BLUE = colors.HexColor("#88BDF5")
INK = colors.HexColor("#152238")
MUTED = colors.HexColor("#52657D")
PALE = colors.HexColor("#EEF4FF")
SOFT = colors.HexColor("#EAF2FB")
WARN = colors.HexColor("#FFF3D6")
RED_SOFT = colors.HexColor("#FFE7E7")


class Rule(Flowable):
    def __init__(self, width=15.4 * cm, color=MINT, height=2):
        super().__init__()
        self.width = width
        self.height = height
        self.color = color

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.height)
        self.canv.line(0, 0, self.width, 0)


class FlowArrow(Flowable):
    def __init__(self, label, width=15.4 * cm):
        super().__init__()
        self.label = label
        self.width = width
        self.height = 24

    def draw(self):
        c = self.canv
        c.setStrokeColor(MINT)
        c.setFillColor(MINT)
        c.setLineWidth(1.3)
        c.line(12, 12, self.width - 16, 12)
        c.line(self.width - 16, 12, self.width - 24, 18)
        c.line(self.width - 16, 12, self.width - 24, 6)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(self.width / 2, 15, self.label)


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="DocTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=25, leading=30, textColor=NAVY, alignment=TA_LEFT, spaceAfter=10,
))
styles.add(ParagraphStyle(
    name="Subtitle", parent=styles["Normal"], fontName="Helvetica",
    fontSize=11.5, leading=16, textColor=MUTED, spaceAfter=12,
))
styles.add(ParagraphStyle(
    name="H1Custom", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=17, leading=22, textColor=NAVY, spaceBefore=7, spaceAfter=7,
))
styles.add(ParagraphStyle(
    name="H2Custom", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=11.5, leading=15, textColor=INK, spaceBefore=6, spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="BodyCustom", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=9.5, leading=14, textColor=INK, spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="Small", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=8, leading=10.5, textColor=MUTED,
))
styles.add(ParagraphStyle(
    name="CardTitle", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=10.5, leading=13, textColor=NAVY, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="CardText", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=8.7, leading=12, textColor=INK,
))
styles.add(ParagraphStyle(
    name="WhiteTitle", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=13, leading=16, textColor=PALE,
))
styles.add(ParagraphStyle(
    name="WhiteText", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=9, leading=13, textColor=PALE,
))


def p(text, style="BodyCustom"):
    return Paragraph(text, styles[style])


def card(title, body, background=SOFT):
    t = Table([[p(title, "CardTitle"), p(body, "CardText")]], colWidths=[4.0 * cm, 11.4 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), background),
        ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#D3E0EF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def bullet(text):
    return Paragraph(f'<font color="#67A98F">&#8226;</font> {text}', styles["BodyCustom"])


def section(title, intro=None):
    items = [p(title, "H1Custom"), Rule(), Spacer(1, 7)]
    if intro:
        items += [p(intro), Spacer(1, 3)]
    return items


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(1.65 * cm, 1.05 * cm, "Zero-Trust Behavioral NAC - Project Explainer")
    canvas.drawRightString(PAGE_W - 1.65 * cm, 1.05 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frame = Frame(1.65 * cm, 1.55 * cm, PAGE_W - 3.3 * cm, PAGE_H - 3.0 * cm, id="main")
    doc = BaseDocTemplate(
        str(OUT), pagesize=A4, leftMargin=1.65 * cm, rightMargin=1.65 * cm,
        topMargin=1.45 * cm, bottomMargin=1.55 * cm,
        pageTemplates=[PageTemplate(id="plain", frames=[frame], onPage=footer)],
        title="Understanding the Zero-Trust Behavioral NAC Project",
        author="Zero-Trust Behavioral NAC project",
    )
    story = []

    # Cover
    story += [Spacer(1, 1.3 * cm), p("UNDERSTANDING YOUR PROJECT", "Small"), Spacer(1, 6)]
    story += [p("Development of a Zero-Trust Network Access Control System Using Machine Learning-Based Behavioral Authentication", "DocTitle")]
    story += [p("A plain-language guide to the outcome, how the system works, what you tested locally, and what you should realistically expect from the research prototype.", "Subtitle"), Spacer(1, 9), Rule(), Spacer(1, 15)]
    cover = Table([[p("The short version", "WhiteTitle")], [p("You are building a web-access security system that does not trust a login forever. It combines verified identity and MFA with privacy-limited in-portal interaction patterns, then asks an enforcement gateway to allow, challenge, restrict, or revoke access to a protected web resource.", "WhiteText")]], colWidths=[15.4 * cm])
    cover.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL),
        ("LEFTPADDING", (0, 0), (-1, -1), 16), ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (-1, -1), 13), ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("LINEBEFORE", (0, 0), (0, -1), 4, MINT),
    ]))
    story += [cover, Spacer(1, 18)]
    story += [card("What it is", "An application-layer zero-trust access-control research prototype. It protects a demo web resource through Caddy, Envoy, a server-side authorization service, Keycloak identity, PostgreSQL records, and a privacy-first browser collector."), Spacer(1, 9)]
    story += [card("What it is not", "It is not a laptop keylogger, a system-wide behavior monitor, a finished commercial product, or physical 802.1X network admission control for Wi-Fi and Ethernet. Those are different scopes."), Spacer(1, 16)]
    story += [p("Current local status: identity, OTP MFA, consent, privacy-limited local telemetry, administrator audit views, protected-resource denial, and revoke-next-request enforcement have been exercised with synthetic local accounts. No real participant research data, ML accuracy result, or production deployment has been claimed.", "BodyCustom")]
    story += [PageBreak()]

    # Meaning
    story += section("1. What outcome are you trying to produce?", "The research question is not simply whether a user can log in. It is whether access to a protected resource can remain conditional on current, explainable evidence.")
    story += [card("Expected end result", "A prototype that can show, with recorded evidence, that a user is authenticated, has completed MFA, has active consent where behavioral data is used, is using an authorized role, and is evaluated again whenever they request a protected resource."), Spacer(1, 8)]
    story += [p("The most important outcome is <b>enforcement</b>, not a dashboard colour or a machine-learning score. If a policy says access must be denied, Envoy must deny the request before the protected application sees it."), Spacer(1, 7)]
    outcome_rows = [
        [p("Layer", "CardTitle"), p("What it contributes", "CardTitle"), p("Your expectation", "CardTitle")],
        [p("Identity + MFA", "CardText"), p("Keycloak verifies password and OTP outside your application.", "CardText"), p("A browser cannot press a fake in-app MFA button to unlock access.", "CardText")],
        [p("Behavioral evidence", "CardText"), p("The portal turns approved in-task events into numeric aggregates.", "CardText"), p("It supplies risk evidence, not proof of identity by itself.", "CardText")],
        [p("Policy", "CardText"), p("Server rules combine role, session, MFA, consent, enrollment and risk.", "CardText"), p("Every decision has an explainable reason code.", "CardText")],
        [p("Gateway", "CardText"), p("Envoy asks the authorization adapter before protected requests proceed.", "CardText"), p("A revoke must affect the next request even if a cookie remains in the browser.", "CardText")],
    ]
    table = Table(outcome_rows, colWidths=[3.1 * cm, 6.2 * cm, 6.1 * cm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), PALE),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D6E6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [table, PageBreak()]

    # Flow
    story += section("2. How the system works in real life", "Think of the system as a chain. The chain is deliberately designed so that no single browser screen can grant itself access.")
    flow_steps = [
        ("1. Sign in", "The user starts at the portal. The backend sends the browser to Keycloak using Authorization Code + PKCE."),
        ("2. Complete MFA", "Password and time-based OTP happen in Keycloak. The backend validates the returned identity token and its authentication context."),
        ("3. Receive an app session", "The backend issues an opaque HttpOnly cookie. The browser does not receive a reusable role header or a long-lived JavaScript token."),
        ("4. Consent and observe", "Only after consent, the participant portal creates numeric feature windows from approved in-portal interactions."),
        ("5. Evaluate risk", "If an approved per-user model exists, the backend can score the window. If it does not, the correct result is insufficient evidence - never invented low risk."),
        ("6. Request protected resource", "Caddy sends the request to Envoy. Envoy calls the internal authorization adapter, which checks the live server-side session and policy."),
        ("7. Enforce", "Envoy permits the upstream resource only for an allow decision. Challenge, restrict, revoke, expired, or missing evidence decisions deny the request."),
    ]
    for i, (title, body) in enumerate(flow_steps):
        story += [card(title, body, SOFT if i % 2 == 0 else colors.white)]
        if i < len(flow_steps) - 1:
            story += [FlowArrow("current verified state is checked again"), Spacer(1, 2)]
    story += [PageBreak()]

    # Privacy
    story += section("3. What is collected, and what is deliberately excluded?", "The design is privacy-first because the research goal is to study aggregate interaction behavior, not to capture private content.")
    collect = [
        "Approximate key hold and interval timing inside an approved non-sensitive task.",
        "Aggregate pointer velocity, acceleration, direction-change and click-duration statistics within the portal.",
        "Aggregate scroll magnitude, focus-loss and navigation counters.",
        "Window duration, quality flags and a replay-resistant event identifier.",
        "Coarse registered-device context such as browser family and time zone, with explicit limitations.",
    ]
    exclude = [
        "Typed text, key names, passwords, OTPs, copied text and input values.",
        "Raw pointer paths, screenshots, microphone, camera, files, IP addresses and device serial numbers.",
        "Any background activity outside the research portal.",
        "A claim that browser telemetry is cryptographic proof of a human identity.",
    ]
    privacy = Table([[p("Collected as numeric aggregates", "CardTitle"), p("Never collected by this prototype", "CardTitle")], [
        KeepTogether([bullet(item) for item in collect]), KeepTogether([bullet(item) for item in exclude])
    ]], colWidths=[7.7 * cm, 7.7 * cm])
    privacy.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#DCF6EB")), ("BACKGROUND", (1, 0), (1, 0), RED_SOFT),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D6E6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [privacy, Spacer(1, 14)]
    story += [card("Important mental model", "The collector measures a small, consented slice of behavior inside a known task. It is not a surveillance system. Its evidence can be forged by a hostile browser, so the policy must never treat it as the only strong authenticator.", WARN), PageBreak()]

    # ML
    story += section("4. What the machine learning part is expected to do", "Machine learning is only one component. It is useful for comparing a new aggregate interaction window to the same participant's enrolled baseline, but it must be controlled like a research experiment.")
    story += [p("For each participant, the planned comparison includes a robust statistical distance baseline, Isolation Forest, One-Class SVM, and a Random Forest benchmark only when labelled genuine and impostor data are sufficient. These models should be trained per user, on numeric feature vectors, with session-separated splits."), Spacer(1, 6)]
    ml_rows = [
        [p("Do expect", "CardTitle"), p("Do not expect", "CardTitle")],
        [p("A model lifecycle: train -> evaluate -> candidate -> authorized promotion -> active -> retire.", "CardText"), p("A model that automatically promotes itself or learns from local demo data without review.", "CardText")],
        [p("Session-grouped train/validation/test splits so windows from one session do not leak into multiple sets.", "CardText"), p("A percentage score presented as a literal probability of attack without calibration evidence.", "CardText")],
        [p("Metrics such as FAR, FRR, precision, recall, F1 and confusion matrices when genuine approved data exists.", "CardText"), p("Claims of accuracy, enterprise readiness or generalization from the synthetic local test accounts.", "CardText")],
    ]
    ml_table = Table(ml_rows, colWidths=[7.7 * cm, 7.7 * cm], repeatRows=1)
    ml_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#DCF6EB")), ("BACKGROUND", (1, 0), (1, 0), RED_SOFT),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D6E6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [ml_table, Spacer(1, 14)]
    story += [card("Why your current local result says insufficient evidence", "Your local practice window is intentionally classified as a non-research test and excluded from model training. With no approved active model, the system must not guess that the behavior is normal. It returns insufficient evidence and keeps protected access denied.", WARN), PageBreak()]

    # Policy
    story += section("5. What zero trust means in this project", "Zero trust here means access is checked by current server-side facts when a protected resource is requested. It does not mean that every user is permanently blocked.")
    policy_rows = [
        [p("Condition", "CardTitle"), p("Expected policy response", "CardTitle"), p("Why", "CardTitle")],
        [p("No valid session", "CardText"), p("Deny / revoke", "CardText"), p("The browser has not proven a current application session.", "CardText")],
        [p("MFA missing or weak", "CardText"), p("Challenge", "CardText"), p("The user must complete real Keycloak reauthentication or OTP before elevated access.", "CardText")],
        [p("Role lacks resource permission", "CardText"), p("Restrict", "CardText"), p("Least privilege stops a participant reaching researcher/admin resources.", "CardText")],
        [p("Missing enrollment or approved behavioral model", "CardText"), p("Restrict", "CardText"), p("Absence of evidence is not treated as evidence of normal behavior.", "CardText")],
        [p("Corroborated high risk", "CardText"), p("Restrict or revoke", "CardText"), p("The gateway stops future protected requests and records why.", "CardText")],
        [p("Low risk, valid role, MFA, consent and enrolled state", "CardText"), p("Allow", "CardText"), p("This is the normal path that future approved research data can validate.", "CardText")],
    ]
    policy_table = Table(policy_rows, colWidths=[4.5 * cm, 3.8 * cm, 7.1 * cm], repeatRows=1)
    policy_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), PALE),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D6E6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [policy_table, PageBreak()]

    # evidence
    story += section("6. What you have already demonstrated locally", "The local environment has been used with synthetic accounts only. The following outcomes were observed, not assumed.")
    evidence = [
        ("Keycloak identity and MFA", "Synthetic participant and synthetic administrator accounts completed OTP MFA. The backend recorded AMR otp and authentication strength 2."),
        ("Participant consent and local test labeling", "A synthetic participant recorded consent, registered a privacy-limited local device context, and submitted one non-sensitive test window. It was excluded from model training."),
        ("Fail-safe behavior", "With no approved model, the window produced insufficient evidence rather than a low-risk allow decision."),
        ("Protected gateway denial", "Caddy -> Envoy -> internal authorization adapter denied protected access for insufficient evidence. The protected upstream has no direct host port."),
        ("Administrator access", "A synthetic admin with MFA strength 2 loaded the server-backed dashboard, which showed pseudonymous sessions and audit events."),
        ("Revoke-next-request", "The synthetic admin revoked an active participant session. The participant's next protected request was denied as session_not_active, with persisted Envoy enforcement evidence."),
    ]
    for title, body in evidence:
        story += [card(title, body)]
        story += [Spacer(1, 5)]
    story += [PageBreak()]

    # expectations and next
    story += section("7. Your realistic expectations from here", "The project is now a functioning local security/research prototype. The next stages turn it into a defensible academic evaluation, not merely a working demo.")
    next_rows = [
        [p("You can expect from the code now", "CardTitle"), p("You must still provide or authorize", "CardTitle")],
        [p("Reproducible local Docker stack, OIDC and OTP integration, privacy-limited collection, auditable decisions, administrator visibility, and real proxy enforcement.", "CardText"), p("Ethics approval, informed consent procedure, five consenting participants, controlled multi-session collection, and any supervised impostor-study design.", "CardText")],
        [p("A safe model lifecycle that refuses to train from local synthetic test windows and refuses to assume low risk when evidence is missing.", "CardText"), p("Approved genuine and controlled impostor data before calculating FAR, FRR, F1, ROC-AUC, EER, detection delay, or any accuracy claim.", "CardText")],
        [p("Production Compose and operational documentation that can be used when infrastructure is available.", "CardText"), p("A real domain, TLS/DNS, server credentials, secret rotation plan, backups, and explicit approval before any remote deployment.", "CardText")],
    ]
    next_table = Table(next_rows, colWidths=[7.7 * cm, 7.7 * cm], repeatRows=1)
    next_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#DCF6EB")), ("BACKGROUND", (1, 0), (1, 0), WARN),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C8D6E6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [next_table, Spacer(1, 15)]
    story += [card("A sensible report conclusion today", "The project demonstrates a locally functioning zero-trust behavioral access-control prototype with real OIDC/MFA integration, privacy-limited aggregate collection, auditable server-side policy decisions, and proxy-enforced session revocation. It does not yet demonstrate empirical behavioral-authentication accuracy or production readiness because real approved research data and infrastructure validation have not occurred.", WARN), Spacer(1, 13)]
    story += [p("Reference materials in the repository: the authoritative build specification, README, implementation-progress report, acceptance criteria, privacy/ethics guide, ML methodology, test plan, and traceability matrix.", "Small")]

    doc.build(story)


if __name__ == "__main__":
    build()
