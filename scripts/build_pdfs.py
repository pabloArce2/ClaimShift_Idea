"""Build the ClaimShift course pitch and Pablo's individual one-pager.

Run from the repository root with: python scripts/build_pdfs.py
Requires reportlab. Source claims and assumptions are visible in this file.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parent.parent
PITCH = ROOT / "Pitch"
PITCH.mkdir(exist_ok=True)
DECK = PITCH / "ClaimShift_Pitch_Deck.pdf"
ONE = PITCH / "Pablo_Individual_One_Pager.pdf"
SW, SH = 960, 540
NAVY = colors.HexColor("#081725")
PANEL = colors.HexColor("#11283A")
PANEL2 = colors.HexColor("#173448")
WHITE = colors.HexColor("#F4F7F9")
MUTED = colors.HexColor("#B3C4CC")
TEAL = colors.HexColor("#30D6C1")
GOLD = colors.HexColor("#F6BD60")
RED = colors.HexColor("#F28D83")

FONT_DIR = Path("C:/Windows/Fonts")
if (FONT_DIR / "arial.ttf").exists():
    pdfmetrics.registerFont(TTFont("CS", str(FONT_DIR / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("CS-Bold", str(FONT_DIR / "arialbd.ttf")))
else:
    FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
    pdfmetrics.registerFont(TTFont("CS", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("CS-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))


def txt(c, value, x, y, size=18, color=WHITE, bold=False):
    c.setFillColor(color)
    c.setFont("CS-Bold" if bold else "CS", size)
    c.drawString(x, y, value)


def lines(c, value, x, y, width, size=16, leading=None, color=WHITE, bold=False):
    leading = leading or size * 1.4
    c.setFillColor(color)
    c.setFont("CS-Bold" if bold else "CS", size)
    for paragraph in value.split("\n"):
        for line in simpleSplit(paragraph, "CS-Bold" if bold else "CS", size, width):
            c.drawString(x, y, line)
            y -= leading
        y -= leading * 0.18
    return y


def panel(c, x, y, w, h, fill=PANEL):
    c.setFillColor(fill)
    c.roundRect(x, y, w, h, 16, stroke=0, fill=1)


def tag(c, label, x, y, fill=TEAL, fg=NAVY, size=11):
    w = pdfmetrics.stringWidth(label, "CS-Bold", size) + 22
    c.setFillColor(fill)
    c.roundRect(x, y - 5, w, 24, 10, stroke=0, fill=1)
    txt(c, label, x + 11, y + 2, size, fg, True)
    return w


def begin(c, n, title, kicker=None):
    c.setFillColor(NAVY)
    c.rect(0, 0, SW, SH, stroke=0, fill=1)
    c.setFillColor(TEAL)
    c.rect(0, SH - 8, SW, 8, stroke=0, fill=1)
    if kicker:
        txt(c, kicker.upper(), 46, 493, 11, TEAL, True)
    txt(c, title, 46, 438, 31, WHITE, True)
    c.setStrokeColor(colors.HexColor("#2B4858"))
    c.line(46, 38, 914, 38)
    txt(c, "CLAIMSHIFT  ·  MODULE 4  ·  FICTIONAL DEMO", 46, 20, 9, MUTED)
    txt(c, f"{n:02d}", 888, 20, 10, MUTED, True)


def bullet(c, value, x, y, width, size=16, color=WHITE):
    c.setFillColor(TEAL)
    c.circle(x + 4, y + 4, 3, stroke=0, fill=1)
    return lines(c, value, x + 18, y, width - 18, size, size * 1.45, color) - 7


def slide(c):
    c.showPage()


def make_deck():
    c = canvas.Canvas(str(DECK), pagesize=(SW, SH), pageCompression=1)
    c.setTitle("ClaimShift — Module 4 pitch deck")
    c.setAuthor("ClaimShift team")

    # 1 — title
    begin(c, 1, "ClaimShift", "The self-driving claims desk")
    txt(c, "Routine claims move. People keep the judgement.", 48, 350, 25, WHITE, True)
    lines(c, "A Slack teammate for small household-content damage claims: inspect evidence, apply one demo policy, propose a route, and learn from adjuster corrections.", 48, 307, 540, 16, 23, MUTED)
    tag(c, "22 fictional claims", 48, 173)
    tag(c, "7 specialist skills", 205, 173, GOLD)
    tag(c, "Human-approved outcomes", 383, 173)
    photo = ROOT / "Demo_Claims/CLM-002/damage-photo.png"
    if photo.exists():
        panel(c, 648, 126, 255, 257, PANEL)
        c.drawImage(ImageReader(str(photo)), 660, 138, width=231, height=232, preserveAspectRatio=True, anchor="c", mask="auto")
        txt(c, "CLM-002 · generated demo image", 659, 110, 10, MUTED)
    slide(c)

    # 2 — problem
    begin(c, 2, "A small claim can consume a full adjuster queue", "Problem")
    cards = [
        ("01", "Evidence chase", "A missing receipt or photo stalls a simple claim; someone has to notice and ask."),
        ("02", "Mixed queues", "A broken lamp and an unsafe electrical incident need different treatment."),
        ("03", "Lost learning", "An adjuster's correction often stays in one thread instead of improving the next review."),
    ]
    for i, (num, head, body) in enumerate(cards):
        x = 46 + i * 292
        panel(c, x, 146, 275, 242)
        txt(c, num, x + 20, 340, 26, TEAL, True)
        txt(c, head, x + 20, 290, 19, WHITE, True)
        lines(c, body, x + 20, 250, 232, 15, 22, MUTED)
    txt(c, "Design goal: faster first response, a visible audit trail, and clear human ownership.", 48, 89, 15, GOLD)
    slide(c)

    # 3 — solution
    begin(c, 3, "One teammate, four explicit routes", "Solution")
    routes = [
        ("REQUEST_EVIDENCE", "Ask for a missing photo or receipt", TEAL),
        ("PROPOSE_PAYMENT", "Show a simulated amount for approval", GOLD),
        ("ADJUSTER_REVIEW", "Package uncertainty for a person", WHITE),
        ("HUMAN_HANDOFF", "Stop and page an on-call adjuster", RED),
    ]
    for i, (name, body, col) in enumerate(routes):
        y = 334 - i * 78
        panel(c, 50, y - 22, 855, 62, PANEL if i % 2 == 0 else PANEL2)
        txt(c, name, 70, y + 3, 16, col, True)
        txt(c, body, 367, y + 3, 15, MUTED)
    txt(c, "ClaimShift may gather evidence and draft proposals. The adjuster decides every claim.", 53, 57, 14, GOLD)
    slide(c)

    # 4 — architecture
    begin(c, 4, "Small judgements feed deterministic rules", "Technical design")
    stages = [
        ("Slack", "channel input"),
        ("VLM", "visible facts"),
        ("System One", "11 typed checks"),
        ("Policy code", "route + €"),
        ("Checker", "independent pass"),
        ("Adjuster", "final decision"),
    ]
    for i, (head, sub) in enumerate(stages):
        x = 48 + i * 151
        panel(c, x, 232, 134, 103)
        txt(c, head, x + 12, 294, 16, TEAL if i < 4 else GOLD, True)
        lines(c, sub, x + 12, 268, 110, 12, 17, MUTED)
        if i < 5:
            txt(c, "›", x + 139, 275, 25, WHITE, True)
    lines(c, "Each typed check has state, type, instructions and criteria. A visual model can describe damage; it cannot establish when it happened or whether a customer intended it.", 52, 179, 846, 17, 26)
    txt(c, "Liquid d1/d1.2 is a planned tool. The current repository uses typed fixture answers and an LLM fallback.", 52, 88, 12, GOLD)
    slide(c)

    # 5 — example
    begin(c, 5, "A lamp claim becomes a €60 proposal", "Claim in action")
    panel(c, 50, 124, 416, 260)
    txt(c, "CLM-002  ·  evidence", 72, 347, 20, TEAL, True)
    y = 308
    for value in ["Description: accidental knock", "Photo: broken ceramic lamp", "Receipt: matching lamp, €80", "No concrete conflict in the demo evidence"]:
        y = bullet(c, value, 72, y, 360, 15)
    panel(c, 489, 124, 416, 260, PANEL2)
    txt(c, "HHC-01 v1  ·  calculation", 511, 347, 20, GOLD, True)
    lines(c, "min(€80 receipt, €200 limit) − €20 deductible = €60 simulated", 511, 294, 353, 22, 34, WHITE, True)
    tag(c, "PROPOSE_PAYMENT", 511, 170, GOLD)
    txt(c, "An adjuster approves or corrects it.", 511, 145, 12, MUTED)
    slide(c)

    # 6 — guardrails
    begin(c, 6, "Autonomy has an edge", "Human governance")
    columns = [
        ("ACTS ALONE", "Open records; check evidence; request missing files; draft digests.", TEAL),
        ("ASKS APPROVAL", "Every payment proposal and final record; >€150 goes to a senior adjuster.", GOLD),
        ("STOPS + PAGES", ">€500 claimed value, safety, customer request, or out-of-scope cause.", RED),
    ]
    for i, (head, body, col) in enumerate(columns):
        x = 47 + i * 293
        panel(c, x, 171, 275, 202)
        txt(c, head, x + 19, 331, 17, col, True)
        lines(c, body, x + 19, 288, 238, 16, 23)
    lines(c, "A hard stop ends analysis: the agent sends an acknowledgement, alerts the on-call person, and waits for a human TAKEOVER or RETURN_TO_AGENT.", 51, 120, 854, 15, 22, MUTED)
    slide(c)

    # 7 — record and moat
    begin(c, 7, "The shared claim record is the product", "System of record + moat")
    labels = ["Submission", "Observations", "Proposal", "Correction", "Final outcome"]
    for i, label in enumerate(labels):
        x = 50 + i * 178
        panel(c, x, 263, 160, 67, PANEL2)
        txt(c, label, x + 10, 290, 13, WHITE, True)
        if i < len(labels) - 1:
            txt(c, "→", x + 163, 286, 20, TEAL, True)
    lines(c, "People and agents read the same append-only record through the claim tools. The proposal stays beside the adjuster's decision, making the difference visible and reusable.", 53, 208, 850, 17, 25)
    lines(c, "Moat hypothesis: proprietary evidence + workflow + reviewed lessons improve future routing and create switching costs. A pilot must test whether that advantage actually compounds.", 53, 126, 850, 15, 22, GOLD)
    slide(c)

    # 8 — learning
    begin(c, 8, "One correction changes the next claim", "Learning loop")
    txt(c, "CLM-003", 55, 353, 17, TEAL, True)
    lines(c, "Adjuster corrects a water-from-neighbour payment proposal → curator drafts lesson HHC-01-L01 → two human approvals activate it.", 192, 353, 695, 15, 22)
    headings = [("Claim", 66), ("Before lesson", 270), ("After lesson", 567)]
    for h, x in headings:
        txt(c, h, x, 244, 13, MUTED, True)
    rows = [
        ("CLM-004 · ceiling leak", "€100 proposal", "ADJUSTER_REVIEW"),
        ("CLM-012 · vase spill", "€70 proposal", "€70 proposal"),
        ("CLM-002 · lamp", "€60 proposal", "€60 proposal"),
    ]
    for i, row in enumerate(rows):
        y = 202 - i * 49
        panel(c, 52, y - 17, 854, 44, PANEL if i % 2 == 0 else PANEL2)
        for value, x in zip(row, [66, 270, 567]):
            txt(c, value, x, y, 13, WHITE if x != 567 or i else GOLD, x == 567)
    txt(c, "Replay passes only if the targeted case flips and nearby cases stay correct.", 54, 57, 14, GOLD)
    slide(c)

    # 9 — Fleet
    begin(c, 9, "Fleet turns the design into a teammate", "Harness engineering")
    cards = [
        ("PROMPT", "AGENTS.md defines purpose, route order, evidence rules, approval boundaries."),
        ("CHANNEL", "@ClaimShift in #claims-desk; one threaded reply per claim and human commands."),
        ("TRIGGERS", "Nightly curator 22:00 UTC; weekday digest 07:00; handoff watchdog 10/13/16."),
        ("TOOLS", "Slack, VLM, optional d1, MCP claim record, policy route, independent checker."),
    ]
    for i, (head, body) in enumerate(cards):
        x = 52 + (i % 2) * 437
        y = 265 if i < 2 else 105
        panel(c, x, y, 417, 138)
        txt(c, head, x + 18, y + 101, 15, TEAL, True)
        lines(c, body, x + 18, y + 71, 376, 14, 20)
    txt(c, "Config is a design spec copied into Fleet; repository tests do not prove live Fleet runs.", 52, 57, 12, GOLD)
    slide(c)

    # 10 — market
    begin(c, 10, "A narrow beachhead with a testable market", "Value + TAM scenario")
    panel(c, 52, 174, 850, 213)
    txt(c, "203.1m", 73, 332, 27, TEAL, True)
    txt(c, "EU households", 73, 301, 13, MUTED)
    txt(c, "× 60%", 257, 332, 26, WHITE, True)
    txt(c, "contents cover*", 257, 301, 13, MUTED)
    txt(c, "× 5%", 449, 332, 26, WHITE, True)
    txt(c, "claim annually*", 449, 301, 13, MUTED)
    txt(c, "× 40%", 634, 332, 26, WHITE, True)
    txt(c, "simple claims*", 634, 301, 13, MUTED)
    c.setStrokeColor(TEAL)
    c.line(72, 277, 882, 277)
    txt(c, "≈ 2.44m target claims / year  ×  €100 assumed handling spend", 74, 240, 20, WHITE, True)
    txt(c, "≈ €244m annual beachhead handling spend (SAM scenario)", 74, 201, 20, GOLD, True)
    lines(c, "*Assumptions to validate with an insurer. The broader contents-claims handling TAM under these inputs is ≈ €609m/year. This is spend addressed, not ClaimShift revenue.", 56, 140, 842, 13, 19, MUTED)
    txt(c, "Source for household count: Eurostat, Household composition statistics (2025).", 56, 71, 11, MUTED)
    slide(c)

    # 11 — current state and ask
    begin(c, 11, "A working course prototype; a clear pilot next", "Roadmap + ask")
    panel(c, 53, 193, 401, 187)
    txt(c, "NOW", 72, 337, 17, TEAL, True)
    lines(c, "22 fictional cases, four generated live-demo photos, HHC-01 rules, tests, MCP record server, Fleet/Slack configuration, and a replayable lesson.", 72, 299, 358, 15, 22)
    panel(c, 474, 193, 429, 187, PANEL2)
    txt(c, "NEXT", 494, 337, 17, GOLD, True)
    lines(c, "Run the full flow live in Fleet; connect a real Liquid d1 tool; collect adjuster feedback; test time saved, override rate, appeals and fairness.", 494, 299, 386, 15, 22)
    txt(c, "Ask: one design-partner insurer and anonymised historical claims for a shadow-mode pilot.", 54, 117, 18, WHITE, True)
    txt(c, "No real payouts. No measured savings claimed yet.", 54, 77, 13, GOLD)
    slide(c)

    # 12 — sources
    begin(c, 12, "Sources and inspirations", "Readings")
    refs = [
        ("Anthropic · The components of agent memory", "anthropic.com/research/components-of-agent-memory"),
        ("LangChain · How to build a knowledge factory", "langchain.com/blog/knowledge-factory"),
        ("a16z · Investing in Lightfield", "a16z.com/announcement/investing-in-lightfield"),
        ("Block · From Hierarchy to Intelligence", "block.xyz/inside/from-hierarchy-to-intelligence"),
        ("Microsoft · Ignite 2026: frontier ecosystem", "blogs.microsoft.com/blog/2026/11/17/ignite-2026-building-the-frontier-ecosystem"),
        ("Liquid AI · Decision Models", "docs.liquid.ai/lfm/models/decision-models"),
        ("NVIDIA · VFlash", "research.nvidia.com/labs/lpr/vflash"),
        ("Eurostat · Household composition statistics", "ec.europa.eu/eurostat/statistics-explained/index.php?title=Household_composition_statistics"),
    ]
    for i, (name, url) in enumerate(refs):
        y = 381 - i * 42
        txt(c, name, 55, y, 13, WHITE, True)
        txt(c, url, 452, y, 10, MUTED)
        c.linkURL("https://" + url, (448, y - 4, 906, y + 15), relative=0)
    slide(c)
    c.save()


def make_one_pager():
    from reportlab.lib.pagesizes import A4

    w, h = A4
    c = canvas.Canvas(str(ONE), pagesize=A4, pageCompression=1)
    c.setTitle("ClaimShift — individual one-page report: the learning loop")
    c.setAuthor("Pablo Arce")
    c.setFillColor(WHITE)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.rect(0, h - 144, w, 144, stroke=0, fill=1)
    txt(c, "CLAIMSHIFT  /  MODULE 4  /  INDIVIDUAL SUBMISSION", 39, h - 38, 9, TEAL, True)
    txt(c, "Turning corrections into", 39, h - 79, 24, WHITE, True)
    txt(c, "a safer claims desk", 39, h - 109, 24, WHITE, True)
    txt(c, "Pablo Arce  ·  3 December 2026", 39, h - 130, 9, MUTED)

    y = h - 170
    y = lines(c, "My design choice is a governed learning loop: when an adjuster corrects ClaimShift, the correction becomes a narrow, tested memory that changes future routing. This lets human judgement compound with the agent's repeatable work without letting the agent rewrite policy or approve payments.", 40, y, w - 80, 10.4, 15.4, NAVY)
    y -= 8

    def heading(label, yy):
        c.setFillColor(TEAL)
        c.rect(39, yy - 3, 5, 16, stroke=0, fill=1)
        txt(c, label, 52, yy, 12, NAVY, True)
        return yy - 25

    y = heading("How the loop works", y)
    y = lines(c, "The shared append-only record keeps the submission, typed visual checks, original proposal and adjuster's correction side by side. A 22:00 UTC curator reads confirmed corrections and drafts a lesson; it cannot activate one on its own. An adjuster posts APPROVE_LESSON, then Fleet's memory-edit approval is a second human gate. The approved lesson enters the active index and is replayed against nearby cases.", 40, y, w - 80, 10.1, 15.0, NAVY)
    y -= 11

    panel(c, 39, y - 76, w - 78, 82, colors.HexColor("#E8F4F1"))
    txt(c, "Replay result", 55, y - 17, 11, NAVY, True)
    lines(c, "CLM-004: €100 proposal → ADJUSTER_REVIEW after lesson HHC-01-L01.  CLM-012: €70 proposal stays unchanged.  CLM-002: €60 proposal stays unchanged.", 55, y - 35, w - 110, 9.4, 13.7, NAVY)
    y -= 105

    y = heading("Why these readings matter", y)
    y = lines(c, "Anthropic's memory work [1] motivates an offline consolidation step rather than loading every old claim into every run. Chase's knowledge factory [2] supplies the agent → flag → curator → maintained knowledge pattern. Nadella's frontier-ecosystem argument [3] explains why the insurer should own the correction record and lessons: human expertise and token capital improve together even if the model changes. Dorsey and Botha [4] suggest the coordination system itself can become an organisational asset. ClaimShift turns those ideas into explicit files, approvals and regression checks.", 40, y, w - 80, 10.1, 15.0, NAVY)
    y -= 9

    y = heading("Limit and measure", y)
    y = lines(c, "A typed check can still be wrong, and a lesson can over-generalise. We therefore require a human decision, keep lesson scope narrow, and replay both affected and unaffected claims. The current proof is a deterministic demo on fictional fixtures, not a measured improvement in live Fleet. In a pilot I would track override rate, reopened claims, appeal outcomes, payout-formula errors and time to first response.", 40, y, w - 80, 10.1, 15.0, NAVY)

    c.setStrokeColor(colors.HexColor("#AFC4C8"))
    c.line(39, 114, w - 39, 114)
    refs = [
        "[1] Anthropic, Components of agent memory (2026): anthropic.com/research/components-of-agent-memory",
        "[2] H. Chase, How to build a knowledge factory (2026): langchain.com/blog/knowledge-factory",
        "[3] Microsoft, Ignite 2026: blogs.microsoft.com/blog/2026/11/17/ignite-2026-building-the-frontier-ecosystem/",
        "[4] J. Dorsey & R. Botha, From Hierarchy to Intelligence: block.xyz/inside/from-hierarchy-to-intelligence",
    ]
    for i, ref in enumerate(refs):
        txt(c, ref, 40, 100 - i * 16, 7.2, NAVY)
    txt(c, "Repo evidence: Fleet_Agent/Learning_Loop.md · engine/lessons.py · python -m engine replay", 40, 26, 7.5, colors.HexColor("#496572"))
    c.save()


if __name__ == "__main__":
    make_deck()
    make_one_pager()
    print(f"Wrote {DECK}")
    print(f"Wrote {ONE}")
