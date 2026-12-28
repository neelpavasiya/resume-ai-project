import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from modules.explainability_engine import get_fairness_disclaimer

def generate_pdf_report(analysis_data: dict, top_role: dict) -> bytes:
    """
    Generates an executive PDF report summarizing the resume screening results,
    skill coverage, match explanations, and learning paths.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#1E3A8A'),
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#475569'),
        spaceAfter=15
    )

    heading2_style = ParagraphStyle(
        'Heading2Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#0F172A'),
        spaceBefore=10,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#334155')
    )

    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=body_style,
        leftIndent=12,
        spaceAfter=3
    )

    disclaimer_style = ParagraphStyle(
        'DisclaimerCustom',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#64748B')
    )

    elements = []

    # Title & Header
    elements.append(Paragraph("Resume AI — Candidate Screening & Skill Gap Report", title_style))
    elements.append(Paragraph("MSc AI Project | Explainable & Unbiased Candidate Assessment System", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563EB'), spaceAfter=12))

    # Candidate & File Metadata
    file_name = analysis_data.get("file_name", "Uploaded Resume")
    analyzed_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    meta_data = [
        [Paragraph("<b>Candidate File:</b>", body_style), Paragraph(file_name, body_style),
         Paragraph("<b>Date:</b>", body_style), Paragraph(analyzed_date, body_style)],
        [Paragraph("<b>Top Matched Role:</b>", body_style), Paragraph(top_role.get("role_name", "N/A"), body_style),
         Paragraph("<b>Category:</b>", body_style), Paragraph(top_role.get("category", "General"), body_style)]
    ]

    meta_table = Table(meta_data, colWidths=[110, 160, 90, 180])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 10))

    # Key Metrics Cards Table
    combined_score = top_role.get("combined_score", 0.0)
    semantic_score = top_role.get("semantic_score", 0.0)
    skill_coverage = top_role.get("skill_coverage", 0.0)

    metrics_data = [
        [
            Paragraph(f"<font size=16 color='#1D4ED8'><b>{combined_score:.1f}%</b></font><br/>Combined Match Score", body_style),
            Paragraph(f"<font size=16 color='#0D9488'><b>{semantic_score:.1f}%</b></font><br/>Semantic Similarity", body_style),
            Paragraph(f"<font size=16 color='#7C3AED'><b>{skill_coverage:.1f}%</b></font><br/>Required Skill Coverage", body_style)
        ]
    ]

    metrics_table = Table(metrics_data, colWidths=[180, 180, 180])
    metrics_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#EFF6FF')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#BFDBFE')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(metrics_table)
    elements.append(Spacer(1, 12))

    # Match Explanation & Reasoning
    elements.append(Paragraph("Match Explanation & Decision Rationale", heading2_style))
    explanation = top_role.get("explanation", {})
    summary = explanation.get("summary", "The resume has been evaluated against job taxonomy criteria.")
    elements.append(Paragraph(f"<b>Summary:</b> {summary}", body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"• <b>Semantic Alignment:</b> {explanation.get('semantic_explanation', '')}", bullet_style))
    elements.append(Paragraph(f"• <b>Skill Coverage:</b> {explanation.get('skill_explanation', '')}", bullet_style))
    elements.append(Spacer(1, 10))

    # Detected Skills
    elements.append(Paragraph("Extracted Resume Skills", heading2_style))
    skills = analysis_data.get("skills", [])
    if skills:
        skill_names = [s.get("skill", "") if isinstance(s, dict) else str(s) for s in skills]
        skills_str = ", ".join(skill_names)
    else:
        skills_str = "No standard skills detected."
    
    elements.append(Paragraph(skills_str, body_style))
    elements.append(Spacer(1, 10))

    # Skill Gap & Learning Recommendations Table
    elements.append(Paragraph(f"Skill Gap & Action Plan ({top_role.get('role_name')})", heading2_style))
    matching_skills = top_role.get("matching_skills", [])
    missing_skills = top_role.get("missing_skills", [])
    learning_paths = top_role.get("learning_paths", [])

    elements.append(Paragraph(f"<b>Matched Skills ({len(matching_skills)}):</b> {', '.join(matching_skills) if matching_skills else 'None'}", body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"<b>Missing Required Skills ({len(missing_skills)}):</b> {', '.join(missing_skills) if missing_skills else 'None'}", body_style))
    elements.append(Spacer(1, 8))

    if learning_paths:
        gap_rows = [[Paragraph("<b>Missing Skill</b>", body_style), Paragraph("<b>Recommended Action Plan</b>", body_style)]]
        for lp in learning_paths:
            gap_rows.append([
                Paragraph(f"<b>{lp.get('skill')}</b>", body_style),
                Paragraph(lp.get("recommendation", ""), body_style)
            ])
        
        gap_table = Table(gap_rows, colWidths=[140, 400])
        gap_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F1F5F9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('PADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        elements.append(gap_table)

    elements.append(Spacer(1, 15))

    # Fairness & Ethics Disclaimer
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#94A3B8'), spaceAfter=8))
    elements.append(Paragraph(get_fairness_disclaimer(), disclaimer_style))

    # Build PDF
    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
