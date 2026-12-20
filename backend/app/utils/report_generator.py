import io
from datetime import datetime, timezone
from typing import Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _safe(val) -> str:
    if val is None:
        return "N/A"
    return str(val).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_analysis_pdf(analysis_data: Dict, recommendations: List[Dict]) -> bytes:
    """Generate a professionally formatted PDF analysis report using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="SkillMatch Resume Analysis Report",
    )

    styles = getSampleStyleSheet()
    indigo = colors.HexColor("#3730A3")
    purple = colors.HexColor("#6D28D9")
    slate_dark = colors.HexColor("#1E293B")
    slate_muted = colors.HexColor("#64748B")
    bg_light = colors.HexColor("#F1F5F9")
    green = colors.HexColor("#059669")
    red = colors.HexColor("#DC2626")

    title_style = ParagraphStyle(
        "SMTitle", parent=styles["Heading1"], fontSize=20, textColor=colors.white, spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "SMSubtitle", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#E0E7FF")
    )
    h2_style = ParagraphStyle(
        "SMH2", parent=styles["Heading2"], fontSize=13, textColor=indigo, spaceBefore=14, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "SMBody", parent=styles["Normal"], fontSize=9.5, textColor=slate_dark, leading=13
    )
    muted_style = ParagraphStyle(
        "SMMuted", parent=styles["Normal"], fontSize=8, textColor=slate_muted, leading=11
    )

    story = []

    # Banner Header
    banner_data = [[
        Paragraph("SkillMatch Analysis Report", title_style),
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        ),
    ]]
    banner = Table(banner_data, colWidths=[4.5 * inch, 2.5 * inch])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), indigo),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(banner)
    story.append(Spacer(1, 12))

    # Candidate & Job Info
    jd = analysis_data.get("job_description", {})
    info_rows = [
        ["Candidate", _safe(analysis_data.get("candidate_name") or "User"), "Resume File", _safe(analysis_data.get("resume_filename"))],
        ["Job Title", _safe(jd.get("job_title")), "Company", _safe(jd.get("company_name") or "Not specified")],
        ["Analysis Date", _safe(str(analysis_data.get("created_at", ""))[:19]), "ATS Heuristic", f"{analysis_data.get('ats_score', 0):.1f} / 100"],
    ]
    info_tbl = Table(info_rows, colWidths=[1.2 * inch, 2.3 * inch, 1.2 * inch, 2.3 * inch])
    info_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), bg_light),
        ("BACKGROUND", (2, 0), (2, -1), bg_light),
        ("TEXTCOLOR", (0, 0), (-1, -1), slate_dark),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(info_tbl)
    story.append(Spacer(1, 12))

    # Overall Score Card
    overall = float(analysis_data.get("overall_score", 0))
    cat = analysis_data.get("compatibility_category", "")
    score_tbl = Table([[
        Paragraph(f"<b>Overall Compatibility Score:</b> {overall:.1f}% ({_safe(cat)})", ParagraphStyle(
            "BigScore", parent=body_style, fontSize=14, textColor=purple
        )),
    ]], colWidths=[7.0 * inch])
    score_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF2FF")),
        ("BOX", (0, 0), (-1, -1), 1, indigo),
        ("PADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(score_tbl)
    story.append(Spacer(1, 4))
    story.append(Paragraph(_safe(analysis_data.get("scoring_note", "")), muted_style))

    # Score Breakdown
    story.append(Paragraph("Component Score Breakdown", h2_style))
    weights = analysis_data.get("weights_used") or {}

    def fmt_comp(val, key):
        if val is None:
            return "Unavailable", "—"
        return f"{val * 100:.1f}%", f"{weights.get(key, 0) * 100:.1f}%"

    t_val, t_w = fmt_comp(analysis_data.get("tfidf_score"), "tfidf")
    k_val, k_w = fmt_comp(analysis_data.get("keyword_score"), "keyword")
    m_val, m_w = fmt_comp(analysis_data.get("semantic_score") if analysis_data.get("semantic_available") else None, "semantic")
    r_val, r_w = fmt_comp(analysis_data.get("skill_score"), "skill")
    e_val, e_w = fmt_comp(analysis_data.get("experience_score") if analysis_data.get("experience_available") else None, "experience")
    sem_label = f"Semantic Similarity ({analysis_data.get('semantic_model') or 'model unavailable'})"

    bd_rows = [
        ["Component", "Score", "Effective Weight"],
        ["TF-IDF Cosine Similarity", t_val, t_w],
        ["Keyword Overlap (TF-IDF weighted)", k_val, k_w],
        [sem_label, m_val, m_w],
        ["Skill Matching", r_val, r_w],
        ["Experience Matching", e_val, e_w],
    ]
    bd_tbl = Table(bd_rows, colWidths=[4.2 * inch, 1.4 * inch, 1.4 * inch])
    bd_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), indigo),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, bg_light]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(bd_tbl)

    # Skills Analysis
    story.append(Paragraph("Skills Analysis", h2_style))
    matched_names = ", ".join(s.get("name", "") for s in analysis_data.get("matched_skills", [])) or "None detected"
    missing_names = ", ".join(s.get("name", "") for s in analysis_data.get("missing_skills", [])) or "None detected"
    add_names = ", ".join(s.get("name", "") for s in analysis_data.get("additional_skills", [])) or "None detected"

    story.append(Paragraph(f"<font color='#059669'><b>Matched Skills:</b></font> {_safe(matched_names)}", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<font color='#DC2626'><b>Missing Skills:</b></font> {_safe(missing_names)}", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Additional Skills:</b> {_safe(add_names)}", body_style))

    # ATS Feedback
    story.append(Paragraph("ATS Optimization Feedback (Heuristic)", h2_style))
    ats_fb = (analysis_data.get("ats_feedback") or {}).get("feedback", [])
    if ats_fb:
        fb_rows = [["Priority", "Category", "Issue & Suggestion"]]
        for item in ats_fb[:10]:
            text = f"<b>{_safe(item.get('issue'))}</b><br/>{_safe(item.get('suggestion'))}"
            fb_rows.append([_safe(item.get("priority")), _safe(item.get("category")), Paragraph(text, body_style)])
        fb_tbl = Table(fb_rows, colWidths=[0.8 * inch, 1.3 * inch, 4.9 * inch])
        fb_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), slate_dark),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, bg_light]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(fb_tbl)
    else:
        story.append(Paragraph("No ATS feedback items available.", body_style))

    # Learning Recommendations
    if recommendations:
        story.append(Paragraph("Recommended Learning Resources", h2_style))
        rec_rows = [["Skill", "Resource Title", "Provider", "Phase"]]
        for rec in recommendations[:15]:
            rec_rows.append([
                _safe(rec.get("skill_name")),
                Paragraph(_safe(rec.get("course_title")), body_style),
                _safe(rec.get("provider")),
                f"Phase {rec.get('phase', 1)}",
            ])
        rec_tbl = Table(rec_rows, colWidths=[1.3 * inch, 3.4 * inch, 1.5 * inch, 0.8 * inch])
        rec_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), purple),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, bg_light]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(rec_tbl)
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            "Note: Course prices, durations, and ratings are not included unless verified from a live provider API.",
            muted_style,
        ))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "Disclaimer: SkillMatch scores and ATS suggestions are internal analytical estimates intended to support "
        "resume improvement and skill planning. They do not represent any external ATS vendor score or guarantee hiring outcomes.",
        muted_style,
    ))

    doc.build(story)
    return buffer.getvalue()
