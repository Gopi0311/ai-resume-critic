"""
services/report_service.py

Generates the downloadable "ResumeX AI Analysis Report" PDF from a
completed Gemini analysis result, using ReportLab's Platypus layer
(SimpleDocTemplate + flowables) rather than raw canvas drawing, so
the report reflows cleanly regardless of how much content is in each
section.
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

_ACCENT = colors.HexColor("#7C5CFF")
_GOOD = colors.HexColor("#1E9E56")
_WARN = colors.HexColor("#C97A0F")
_BAD = colors.HexColor("#D64545")
_MUTED = colors.HexColor("#5B6472")
_BORDER = colors.HexColor("#D8DCE3")


def _score_color(score: float):
    if score >= 75:
        return _GOOD
    if score >= 50:
        return _WARN
    return _BAD


def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("RXTitle", parent=base["Title"], textColor=_ACCENT, fontSize=22),
        "tagline": ParagraphStyle("RXTagline", parent=base["Normal"], textColor=_MUTED, fontSize=10),
        "h2": ParagraphStyle(
            "RXH2", parent=base["Heading2"], textColor=colors.HexColor("#1A1F29"), spaceBefore=14, spaceAfter=6
        ),
        "body": ParagraphStyle("RXBody", parent=base["Normal"], fontSize=10, leading=14, alignment=TA_LEFT),
        "meta": ParagraphStyle("RXMeta", parent=base["Normal"], fontSize=9, textColor=_MUTED),
    }
    return styles


def generate_analysis_report(
    analysis_result: dict[str, Any],
    resume_name: str,
    target_job: str,
    experience_level: str,
) -> bytes:
    """Build the full PDF report and return it as raw bytes (for st.download_button)."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        title="ResumeX AI Analysis Report",
    )
    styles = _build_styles()
    story: list = []

    # --- Header ---
    story.append(Paragraph("ResumeX AI — Analysis Report", styles["title"]))
    story.append(Paragraph('"Your AI Resume. Your Brutal Recruiter."', styles["tagline"]))
    story.append(Spacer(1, 10))
    meta_line = (
        f"Candidate resume: {resume_name or 'Untitled'} &nbsp;|&nbsp; "
        f"Target role: {target_job or 'Not specified'} &nbsp;|&nbsp; "
        f"Experience level: {experience_level or 'Not specified'} &nbsp;|&nbsp; "
        f"Generated: {datetime.now().strftime('%B %d, %Y')}"
    )
    story.append(Paragraph(meta_line, styles["meta"]))
    story.append(Spacer(1, 14))

    # --- Score summary table ---
    score_rows = [
        ["Overall", "ATS", "Keywords", "Skills", "Experience", "Projects", "Formatting"],
        [
            str(analysis_result.get(k, "-"))
            for k in (
                "overall_score",
                "ats_score",
                "keyword_match_score",
                "skills_score",
                "experience_score",
                "projects_score",
                "formatting_score",
            )
        ],
    ]
    score_table = Table(score_rows, colWidths=[0.95 * inch] * 7)
    score_cell_colors = [
        _score_color(analysis_result.get(k, 0))
        for k in (
            "overall_score",
            "ats_score",
            "keyword_match_score",
            "skills_score",
            "experience_score",
            "projects_score",
            "formatting_score",
        )
    ]
    table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F4F2FF")),
        ("TEXTCOLOR", (0, 0), (-1, 0), _MUTED),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTSIZE", (0, 1), (-1, 1), 14),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, _BORDER),
    ]
    for i, c in enumerate(score_cell_colors):
        table_style.append(("TEXTCOLOR", (i, 1), (i, 1), c))
    score_table.setStyle(TableStyle(table_style))
    story.append(score_table)
    story.append(Spacer(1, 6))

    # --- Final summary ---
    if analysis_result.get("final_summary"):
        story.append(Paragraph("Verdict", styles["h2"]))
        story.append(Paragraph(analysis_result["final_summary"], styles["body"]))

    # --- Strengths / Weaknesses ---
    if analysis_result.get("strengths"):
        story.append(Paragraph("Strengths", styles["h2"]))
        story.append(
            ListFlowable(
                [ListItem(Paragraph(s, styles["body"])) for s in analysis_result["strengths"]],
                bulletType="bullet",
            )
        )
    if analysis_result.get("weaknesses"):
        story.append(Paragraph("Weaknesses", styles["h2"]))
        story.append(
            ListFlowable(
                [ListItem(Paragraph(w, styles["body"])) for w in analysis_result["weaknesses"]],
                bulletType="bullet",
            )
        )

    # --- Missing keywords ---
    missing = analysis_result.get("missing_keywords") or []
    if missing:
        story.append(Paragraph("Missing Keywords", styles["h2"]))
        rows = [["Skill", "Category", "Importance"]]
        for kw in missing:
            if isinstance(kw, dict):
                rows.append([kw.get("skill", ""), kw.get("category", ""), kw.get("importance", "")])
            else:
                rows.append([str(kw), "", ""])
        kw_table = Table(rows, colWidths=[2.2 * inch, 2.2 * inch, 1.5 * inch])
        kw_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F4F2FF")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, _BORDER),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(kw_table)
        story.append(Spacer(1, 6))

    # --- Skill gaps ---
    tech_gaps = analysis_result.get("technical_skill_gaps") or []
    soft_gaps = analysis_result.get("soft_skill_gaps") or []
    if tech_gaps or soft_gaps:
        story.append(Paragraph("Skill Gaps", styles["h2"]))
        gap_text = ""
        if tech_gaps:
            gap_text += "<b>Technical:</b> " + ", ".join(tech_gaps) + "<br/>"
        if soft_gaps:
            gap_text += "<b>Soft skills:</b> " + ", ".join(soft_gaps)
        story.append(Paragraph(gap_text, styles["body"]))

    # --- Weak bullets ---
    weak_bullets = analysis_result.get("weak_bullets") or []
    if weak_bullets:
        story.append(Paragraph("Bullet Point Rewrites", styles["h2"]))
        for b in weak_bullets:
            if not isinstance(b, dict):
                continue
            story.append(
                Paragraph(
                    f"<b>Original:</b> {b.get('original', '')}<br/>"
                    f"<b>Problem:</b> {b.get('problem', '')}<br/>"
                    f"<b>Improved:</b> {b.get('improved', '')}",
                    styles["body"],
                )
            )
            story.append(Spacer(1, 6))

    # --- Recruiter roast ---
    if analysis_result.get("recruiter_roast"):
        story.append(Paragraph("Recruiter Roast", styles["h2"]))
        story.append(Paragraph(analysis_result["recruiter_roast"], styles["body"]))

    # --- Recommendations / priority actions ---
    if analysis_result.get("priority_actions"):
        story.append(Paragraph("Priority Actions", styles["h2"]))
        story.append(
            ListFlowable(
                [ListItem(Paragraph(a, styles["body"])) for a in analysis_result["priority_actions"]],
                bulletType="1",
            )
        )
    if analysis_result.get("recommendations"):
        story.append(Paragraph("Recommendations", styles["h2"]))
        story.append(
            ListFlowable(
                [ListItem(Paragraph(r, styles["body"])) for r in analysis_result["recommendations"]],
                bulletType="bullet",
            )
        )

    story.append(Spacer(1, 16))
    story.append(Paragraph("Generated by ResumeX AI — resumex.ai (placeholder)", styles["meta"]))

    doc.build(story)
    return buffer.getvalue()
