"""PDF reports (AIP-8): one teacher report per project/batch, one PDF per student.

Uses reportlab with DejaVu Sans so that Russian and Kazakh letters render correctly.
"""
from __future__ import annotations

import os
from datetime import datetime

from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# bundled copy first (works on Windows and macOS), then the usual Linux locations
FONT_DIRS = [os.path.join(os.path.dirname(__file__), "fonts"),
             "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu"]
CLASS_NAMES = ["Human-written", "AI-generated", "AI + humanizer"]
STATUS_COLORS = {"Verified": "#1b7f3b", "OK": "#1b7f3b", "Reachable": "#1b7f3b",
                 "Not verified": "#9a6700", "Warning": "#9a6700", "Partly matching": "#9a6700",
                 "Redirect": "#9a6700", "Not checked": "#57606a",
                 "Broken": "#b3261e", "Mismatch": "#b3261e", "Not in bibliography": "#b3261e"}


def _register_fonts() -> str:
    for d in FONT_DIRS:
        reg, bold = os.path.join(d, "DejaVuSans.ttf"), os.path.join(d, "DejaVuSans-Bold.ttf")
        if os.path.exists(reg):
            pdfmetrics.registerFont(TTFont("DejaVu", reg))
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold if os.path.exists(bold) else reg))
            pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")
            return "DejaVu"
    return "Helvetica"  # Latin only; add DejaVuSans.ttf to services/fonts for Cyrillic


FONT = _register_fonts()
BOLD = "DejaVu-Bold" if FONT == "DejaVu" else "Helvetica-Bold"
_ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=_ss["Heading1"], fontName=BOLD, fontSize=16, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=_ss["Heading2"], fontName=BOLD, fontSize=12.5, spaceBefore=10)
BODY = ParagraphStyle("b", parent=_ss["BodyText"], fontName=FONT, fontSize=10, leading=13.5)
SMALL = ParagraphStyle("s", parent=BODY, fontSize=8.5, leading=11, textColor=colors.HexColor("#444"))
NOTICE = ParagraphStyle("n", parent=BODY, backColor=colors.HexColor("#fff4e0"),
                        borderColor=colors.HexColor("#e0a030"), borderWidth=0.6,
                        borderPadding=6, spaceBefore=4, spaceAfter=10)


def _esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _table(rows, widths, header=True):
    data = [[Paragraph(_esc(c) if not isinstance(c, Paragraph) else c, SMALL)
             if not isinstance(c, Paragraph) else c for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9ced6")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f5")))
    t.setStyle(TableStyle(st))
    return t


def _status(s: str) -> Paragraph:
    c = STATUS_COLORS.get(s, "#24292f")
    return Paragraph(f'<font color="{c}"><b>{_esc(s)}</b></font>', SMALL)


def _bar_chart(labels: list[str], values: list[float]) -> Drawing:
    h = 26 * len(labels) + 30
    d = Drawing(170 * mm, h)
    ch = HorizontalBarChart()
    ch.x, ch.y, ch.width, ch.height = 45 * mm, 15, 115 * mm, h - 30
    ch.data = [[round(v * 100, 1) for v in values]]
    ch.categoryAxis.categoryNames = labels
    ch.categoryAxis.labels.fontName = FONT
    ch.valueAxis.labels.fontName = FONT
    ch.valueAxis.valueMin, ch.valueAxis.valueMax = 0, 100
    ch.valueAxis.valueStep = 20
    ch.bars[0].fillColor = colors.HexColor("#2f6fdd")
    ch.barLabelFormat = "%.0f%%"
    ch.barLabels.fontName = FONT
    ch.barLabels.nudge = 12
    d.add(ch)
    return d


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 7.5)
    canvas.setFillColor(colors.HexColor("#666"))
    canvas.drawString(18 * mm, 10 * mm, "Decision support only. Not proof of misconduct. "
                      "Final decisions are made by the instructor.")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"p. {doc.page}")
    canvas.restoreState()


def contribution_section(c: dict) -> list:
    out = [Paragraph("Contribution indicators", H2),
           Paragraph(_esc(c.get("notice", "")), NOTICE)]
    studs = c["students"]
    out.append(_bar_chart([s["label"] for s in studs][::-1],
                          [s["combined_share"] for s in studs][::-1]))
    comps = c["components_used"]
    w = c.get("weights", {})
    head = ["Rank", "Student", "Combined"] + [f"{k} ({w.get(k, 0):.0%})" for k in comps]
    rows = [head] + [[s["rank"], s["label"], f"{s['combined_share']:.0%}"]
                     + [f"{s['shares'][k]:.0%}" for k in comps] for s in studs]
    width = 170 * mm
    out.append(_table(rows, [12 * mm, 50 * mm, 22 * mm] + [(width - 84 * mm) / max(len(comps), 1)] * len(comps)))
    out.append(Spacer(1, 6))
    for s in studs:
        cnt = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in s.get("counts", {}).items()) or "no activity found"
        ev = "".join(f"<br/>• {_esc(e)}" for e in s.get("evidence", []))
        out.append(KeepTogether([Paragraph(f"<b>{_esc(s['label'])}</b> — {_esc(cnt)}{ev}", BODY),
                                 Spacer(1, 4)]))
    return out


def text_section(r: dict) -> list:
    out = [Paragraph(f"{_esc(r['student'])} — {_esc(r.get('file', ''))} "
                     f"({_esc(r.get('lang', ''))})", H2)]
    probs = r.get("probs")
    if probs:
        best = max(range(3), key=lambda i: probs[i])
        out.append(Paragraph(
            "AI-text estimate: " + ", ".join(f"{CLASS_NAMES[i]} {probs[i]}%" for i in range(3))
            + f". Most likely class: <b>{CLASS_NAMES[best]}</b> (an estimate, not a verdict).", BODY))
    frags = r.get("fragments") or []
    if frags:
        rows = [["Fragment", "Signal", "Why it is flagged"]] + [
            [f[0][:220], CLASS_NAMES[f[1] - 1] if isinstance(f[1], int) and 1 <= f[1] <= 3 else f[1], f[2]]
            for f in frags]
        out += [Spacer(1, 4), _table(rows, [72 * mm, 26 * mm, 72 * mm])]
    for key, title in (("refs", "References"), ("links", "Links and DOIs"),
                       ("figs", "Figures and diagrams"), ("nums", "Calculated results")):
        items = r.get(key) or []
        if items:
            rows = [["Item", "Status", "Evidence"]] + [[i[0], _status(i[1]), i[2]] for i in items]
            out += [Paragraph(title, ParagraphStyle("h3", parent=BODY, fontName=BOLD, spaceBefore=6)),
                    _table(rows, [62 * mm, 30 * mm, 78 * mm])]
    return out


def build_teacher_report(path: str, title: str, *, instructor: str = "",
                         contribution: dict | None = None,
                         text_reports: list[dict] | None = None) -> str:
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm, title=title)
    story = [Paragraph(_esc(title), H1),
             Paragraph(f"Teacher report · generated {datetime.now():%d.%m.%Y %H:%M}"
                       + (f" · {_esc(instructor)}" if instructor else ""), SMALL),
             Paragraph("This report prepares evidence for the instructor. Statuses such as "
                       "'Not verified' mean the item could not be confirmed automatically and "
                       "needs a manual check; they are not findings of misconduct. Students see "
                       "their own report only after the instructor releases it.", NOTICE)]
    if text_reports:
        rows = [["Student", "File", "Lang", "Human / AI / AI+hum.", "Issues found"]]
        for r in text_reports:
            issues = sum(1 for k in ("refs", "links", "figs", "nums") for i in r.get(k) or []
                         if i[1] not in ("Verified", "OK", "Reachable"))
            p = r.get("probs") or ["–"] * 3
            rows.append([r["student"], r.get("file", ""), r.get("lang", ""),
                         f"{p[0]}% / {p[1]}% / {p[2]}%", str(issues)])
        story += [Paragraph("Batch overview", H2),
                  _table(rows, [36 * mm, 52 * mm, 12 * mm, 40 * mm, 30 * mm])]
    if contribution:
        story += contribution_section(contribution)
    for r in text_reports or []:
        story += [PageBreak()] + text_section(r)
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return path


def build_student_report(path: str, report: dict) -> str:
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm)
    story = [Paragraph("Your report", H1),
             Paragraph("This report was reviewed and released by your instructor. It shows "
                       "estimates and automatic checks with their evidence. If you disagree, "
                       "you can request a review in the platform.", NOTICE)]
    story += text_section(report)
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return path
