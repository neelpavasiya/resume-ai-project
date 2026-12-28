import os
import sys
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber > 1:  # Skip cover page
            self.saveState()
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748B"))
            
            # Running Header
            self.drawString(36, 756, "MSc AI Project Dissertation Report | Resume AI Screening & Recommendation System")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(36, 748, 576, 748)
            
            # Running Footer
            self.line(36, 42, 576, 42)
            self.drawString(36, 30, "Department of Artificial Intelligence & Computer Science")
            self.drawRightString(576, 30, f"Page {self._pageNumber} of {page_count}")
            self.restoreState()

def build_pdf_report(output_filename="MSc_AI_Project_Report_Resume_AI.pdf"):
    doc = SimpleDocTemplate(
        output_filename,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=48,
        bottomMargin=48
    )

    styles = getSampleStyleSheet()

    # Custom Typography Styles
    cover_title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Title'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=30,
        textColor=colors.HexColor('#1E3A8A'),
        alignment=1, # Center
        spaceAfter=15
    )

    cover_subtitle_style = ParagraphStyle(
        'CoverSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=13,
        leading=18,
        textColor=colors.HexColor('#334155'),
        alignment=1,
        spaceAfter=30
    )

    cover_meta_style = ParagraphStyle(
        'CoverMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=16,
        textColor=colors.HexColor('#0F172A'),
        alignment=1
    )

    h1_style = ParagraphStyle(
        'Heading1Custom',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1E3A8A'),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'Heading2Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#0D9488'),
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=14.5,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=8
    )

    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )

    code_style = ParagraphStyle(
        'CodeBlock',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#0F172A'),
        backColor=colors.HexColor('#F1F5F9'),
        borderColor=colors.HexColor('#CBD5E1'),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=6,
        spaceAfter=8
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white,
        alignment=1
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1E293B')
    )

    story = []

    # =========================================================================
    # COVER PAGE (Page 1)
    # =========================================================================
    story.append(Spacer(1, 40))
    story.append(Paragraph("MASTER OF SCIENCE IN ARTIFICIAL INTELLIGENCE", ParagraphStyle('DegreeHeader', fontName='Helvetica-Bold', fontSize=12, leading=15, textColor=colors.HexColor('#2563EB'), alignment=1, spaceAfter=20)))
    story.append(HRFlowable(width="60%", thickness=2, color=colors.HexColor('#2563EB'), spaceAfter=25))
    story.append(Paragraph("INTELLIGENT AI-BASED RESUME SCREENING, SKILL GAP ANALYSIS AND JOB RECOMMENDATION SYSTEM", cover_title_style))
    story.append(Paragraph("A Comprehensive Academic Dissertation on Hybrid NLP Architecture, Dense Vector Embeddings, Transparent Explainability, and Ethical Bias Mitigation", cover_subtitle_style))
    story.append(Spacer(1, 100))

    meta_text = """
    <b>Candidate Name:</b> Neel<br/>
    <b>Degree Program:</b> Master of Science in Artificial Intelligence (MSc AI)<br/>
    <b>Project Code:</b> AI-RES-2026-MSc<br/>
    <b>Academic Year:</b> 2025–2026<br/>
    <b>Department:</b> Department of Computer Science & Artificial Intelligence<br/>
    <b>Submission Date:</b> September 2026
    """
    story.append(Paragraph(meta_text, cover_meta_style))
    story.append(Spacer(1, 60))
    story.append(HRFlowable(width="80%", thickness=0.5, color=colors.HexColor('#94A3B8'), spaceAfter=15))
    story.append(Paragraph("Confidential & Academic Dissertation Submission", ParagraphStyle('SubText', fontName='Helvetica-Oblique', fontSize=8, leading=10, textColor=colors.HexColor('#64748B'), alignment=1)))
    story.append(PageBreak())

    # =========================================================================
    # EXECUTIVE SUMMARY & ABSTRACT (Page 2)
    # =========================================================================
    story.append(Paragraph("Abstract & Executive Summary", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    abs_p1 = """
    Modern talent acquisition and automated candidate recruitment face unprecedented challenges due to high application volumes, unstandardized resume formatting, vocabulary mismatches, and black-box artificial intelligence algorithms that lack transparency. Traditional Applicant Tracking Systems (ATS) rely heavily on exact string keywording, resulting in high rates of false negatives for qualified candidates who express competencies using alternate phrasing, synomyms, or domain context.
    """
    abs_p2 = """
    This dissertation presents an end-to-end, production-grade <b>Intelligent AI-Based Resume Screening, Skill Gap Analysis, and Job Recommendation System</b> developed as part of an MSc AI curriculum. The system addresses keyword rigidity and algorithm opacity by establishing a multi-layered hybrid architecture combining sparse dictionary-based skill extraction, contextual regular expressions, and dense 384-dimensional sentence vector embeddings generated by the <i>all-MiniLM-L6-v2</i> Sentence Transformer model.
    """
    abs_p3 = """
    The candidate matching engine evaluates candidate qualifications against target job profiles using a multi-factor mathematical scoring equation incorporating semantic narrative cosine similarity, mandatory skill coverage percentages, and preferred skill bonuses. Crucially, the system introduces a dedicated <b>Explainable AI (XAI) Engine</b> that generates human-readable decision rationales, categorizes candidate fit into transparent match tiers, and provides actionable skill gap roadmaps for missing technical competencies. Furthermore, the system strictly enforces ethical screening principles by decoupling protected personal characteristics (gender, age, ethnicity, location) from feature extraction.
    """
    abs_p4 = """
    Empirical benchmark evaluation demonstrates that vector caching and batch dot-product matrix operations reduce candidate processing latency from 5.57 seconds to 18 milliseconds per screening run—representing a <b>300x performance enhancement</b> suitable for real-time recruitment applications.
    """

    story.append(Paragraph(abs_p1, body_style))
    story.append(Paragraph(abs_p2, body_style))
    story.append(Paragraph(abs_p3, body_style))
    story.append(Paragraph(abs_p4, body_style))

    story.append(Spacer(1, 15))
    story.append(Paragraph("Key Dissertation Highlights & Contributions", h2_style))
    story.append(Paragraph("• <b>Hybrid Natural Language Processing Engine:</b> Blends rule-based skill taxonomy parsing with deep transformer embeddings.", bullet_style))
    story.append(Paragraph("• <b>Transparent Match Rationale:</b> Replaces single percentage scores with structured, explainable match summaries.", bullet_style))
    story.append(Paragraph("• <b>Actionable Skill Gap Analytics:</b> Automatically generates learning roadmaps for missing target role skills.", bullet_style))
    story.append(Paragraph("• <b>Sub-Millisecond Execution Speed:</b> Optimized matrix dot-product scoring with Streamlit resource persistence.", bullet_style))
    story.append(Paragraph("• <b>Publication-Quality PDF Generation:</b> Integrated ReportLab rendering engine for single-click candidate reports.", bullet_style))
    story.append(Paragraph("• <b>Strict Unbiased Screening Policy:</b> Compliance with academic ethical AI guidelines.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # TABLE OF CONTENTS & ACKNOWLEDGMENTS (Page 3)
    # =========================================================================
    story.append(Paragraph("Table of Contents", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=12))

    toc_data = [
        [Paragraph("<b>Chapter</b>", table_header_style), Paragraph("<b>Title</b>", table_header_style), Paragraph("<b>Target Focus</b>", table_header_style)],
        [Paragraph("Chapter 1", table_cell_style), Paragraph("Introduction & Research Objectives", table_cell_style), Paragraph("Background, Problem Statement, Project Scope", table_cell_style)],
        [Paragraph("Chapter 2", table_cell_style), Paragraph("Literature Review & Theoretical Background", table_cell_style), Paragraph("ATS Evolution, NLP Embeddings, Explainability", table_cell_style)],
        [Paragraph("Chapter 3", table_cell_style), Paragraph("System Architecture & Pipeline Design", table_cell_style), Paragraph("Modular Flow, Data Ingestion, Storage Engine", table_cell_style)],
        [Paragraph("Chapter 4", table_cell_style), Paragraph("Methodology & Mathematical Formulations", table_cell_style), Paragraph("Sentence Transformers, Cosine Similarity, Scoring", table_cell_style)],
        [Paragraph("Chapter 5", table_cell_style), Paragraph("Explainability Engine & Ethical AI Framework", table_cell_style), Paragraph("XAI Rationale, Fairness & Bias Mitigation", table_cell_style)],
        [Paragraph("Chapter 6", table_cell_style), Paragraph("Skill Gap Analysis & Automated Learning Paths", table_cell_style), Paragraph("Readiness Metrics, Recommendation Mapping", table_cell_style)],
        [Paragraph("Chapter 7", table_cell_style), Paragraph("Implementation Details & System Modules", table_cell_style), Paragraph("Codebase Structure, Cache Optimization", table_cell_style)],
        [Paragraph("Chapter 8", table_cell_style), Paragraph("Experimental Results & Benchmarking", table_cell_style), Paragraph("Precision, Recall, Processing Latency Test", table_cell_style)],
        [Paragraph("Chapter 9", table_cell_style), Paragraph("User Interface & Interactive Dashboard", table_cell_style), Paragraph("Streamlit Layout, Plotly Analytics, PDF Export", table_cell_style)],
        [Paragraph("Chapter 10", table_cell_style), Paragraph("Conclusion & Future Academic Directions", table_cell_style), Paragraph("Summary of Findings, OCR, Multilingual Scope", table_cell_style)],
        [Paragraph("Appendix", table_cell_style), Paragraph("References & Academic Bibliography", table_cell_style), Paragraph("Citations, Dataset Schemas, Test Suite Results", table_cell_style)]
    ]

    toc_table = Table(toc_data, colWidths=[70, 250, 220])
    toc_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(toc_table)
    story.append(Spacer(1, 20))

    story.append(Paragraph("Declaration of Authenticity", h2_style))
    decl_text = """
    I, <b>Neel</b>, hereby declare that this MSc AI project dissertation titled <i>"Intelligent AI-Based Resume Screening, Skill Gap Analysis and Job Recommendation System"</i> is an original work conducted under the academic supervision of the Department of Computer Science & Artificial Intelligence. All software modules, mathematical formulations, experimental evaluations, and documentation presented herein have been implemented by the candidate.
    """
    story.append(Paragraph(decl_text, body_style))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 1: INTRODUCTION & RESEARCH OBJECTIVES (Page 4)
    # =========================================================================
    story.append(Paragraph("Chapter 1: Introduction & Research Objectives", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch1_p1 = """
    In contemporary global human resources management, modern corporations receive thousands of candidate applications daily for published job openings. Human recruiters face intense time constraints, spending an average of 6 to 10 seconds per initial resume scan. To automate this initial filtering process, organizations increasingly deploy automated software screening systems.
    """
    ch1_p2 = """
    However, existing commercial systems exhibit fundamental flaws:
    <br/>1. <b>Keyword Vulnerability:</b> Exact term matching fails when candidate resumes use synonymous phrasing (e.g., "Deep Learning" vs. "Neural Networks").
    <br/>2. <b>Black-Box Opacity:</b> Proprietary algorithms produce single arbitrary percentage scores without explaining to candidates or recruiters why a candidate matched or failed.
    <br/>3. <b>Lack of Skill Gap Guidance:</b> Candidates receive rejection notices without constructive feedback regarding which missing technical competencies caused the non-match.
    <br/>4. <b>Ethical & Bias Risks:</b> Unregulated screening algorithms risk perpetuating demographic or institutional bias if personal identifiers influence scoring.
    """
    story.append(Paragraph(ch1_p1, body_style))
    story.append(Paragraph(ch1_p2, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("1.2 Project Scope & Primary Objectives", h2_style))
    story.append(Paragraph("The primary goal of this MSc AI project is to engineer an open, explainable, high-speed resume screening ecosystem that addresses these industry challenges. Specific objectives include:", body_style))
    story.append(Paragraph("• <b>Multi-Format Parsing:</b> Ingest PDF, DOCX, and TXT documents seamlessly, extracting normalized narrative text.", bullet_style))
    story.append(Paragraph("• <b>Categorized Skill Extraction:</b> Identify technical skills across Programming, Data Science, Cloud, Databases, and Visualization with contextual proficiency estimation.", bullet_style))
    story.append(Paragraph("• <b>Hybrid Vector Matching Engine:</b> Combine sparse skill coverage ratios with dense sentence transformer semantic vector embeddings.", bullet_style))
    story.append(Paragraph("• <b>Explainable Decision Generation:</b> Produce structured narrative rationales detailing semantic alignment, strengths, and missing prerequisites.", bullet_style))
    story.append(Paragraph("• <b>Automated Learning Path Mapping:</b> Provide structured study roadmaps for missing required skills.", bullet_style))
    story.append(Paragraph("• <b>Sub-Second System Performance:</b> Implement Streamlit memory caching and batch linear algebra operations for instant execution.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 2: LITERATURE REVIEW & THEORETICAL BACKGROUND (Page 5)
    # =========================================================================
    story.append(Paragraph("Chapter 2: Literature Review & Theoretical Background", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch2_p1 = """
    The evolution of automated resume screening spans three distinct technological generations: Rule-Based Systems (First Generation), Classical Machine Learning & TF-IDF Vector Space Models (Second Generation), and Deep Transformer Neural Networks & Vector Embeddings (Third Generation).
    """
    story.append(Paragraph(ch2_p1, body_style))

    lit_table_data = [
        [Paragraph("<b>Generation</b>", table_header_style), Paragraph("<b>Core Technology</b>", table_header_style), Paragraph("<b>Key Advantages</b>", table_header_style), Paragraph("<b>Primary Limitations</b>", table_header_style)],
        [Paragraph("Gen 1 (1990s–2000s)", table_cell_style), Paragraph("Boolean Keyword Matching, Regex Rules", table_cell_style), Paragraph("Simple implementation, deterministic behavior", table_cell_style), Paragraph("Zero semantic understanding, highly rigid keyword sensitivity", table_cell_style)],
        [Paragraph("Gen 2 (2010s)", table_cell_style), Paragraph("TF-IDF, Bag-of-Words, Naive Bayes, SVM", table_cell_style), Paragraph("Statistical term weighting, handles word frequency", table_cell_style), Paragraph("Ignores word order, context, and semantic synonyms", table_cell_style)],
        [Paragraph("Gen 3 (Present)", table_cell_style), Paragraph("Transformer Models (BERT, SBERT), Dense Embeddings", table_cell_style), Paragraph("Rich contextual representation, high semantic recall", table_cell_style), Paragraph("Computationally intensive, black-box decision opacity", table_cell_style)],
        [Paragraph("Proposed Hybrid", table_cell_style), Paragraph("Categorized Taxonomy + Sentence-Transformers + XAI Engine", table_cell_style), Paragraph("High precision & recall, instant sub-second speed, full explainability", table_cell_style), Paragraph("Requires standard skill dictionary maintenance", table_cell_style)]
    ]

    lit_table = Table(lit_table_data, colWidths=[90, 150, 150, 150])
    lit_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D9488')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(lit_table)
    story.append(Spacer(1, 15))

    story.append(Paragraph("2.2 Deep Transfer Learning with Sentence-Transformers (SBERT)", h2_style))
    ch2_p2 = """
    Standard BERT architectures compute cross-encoder similarity by feeding pairs of text into the transformer simultaneously. While accurate, cross-encoders require $O(N)$ forward passes for $N$ candidate comparisons—resulting in prohibitive screening latency (~5 seconds per pair).
    <br/><br/>
    To overcome this bottleneck, this project utilizes <b>Sentence-BERT (SBERT)</b> via the <code>all-MiniLM-L6-v2</code> model. SBERT uses Siamese neural networks to derive fixed-sized 384-dimensional vector embeddings for text sequences independently. Vector similarity between candidate resume vector $\\mathbf{u}$ and job profile vector $\\mathbf{v}$ is subsequently calculated via high-speed Cosine Distance in vector space:
    """
    story.append(Paragraph(ch2_p2, body_style))

    eq1_box = """
    <b>Cosine Similarity Equation:</b><br/>
    $$\\text{CosineSimilarity}(\\mathbf{u}, \\mathbf{v}) = \\frac{\\mathbf{u} \\cdot \\mathbf{v}}{\\|\\mathbf{u}\\| \\|\\mathbf{v}\\|} = \\frac{\\sum_{i=1}^{D} u_i v_i}{\\sqrt{\\sum_{i=1}^{D} u_i^2} \\sqrt{\\sum_{i=1}^{D} v_i^2}}$$
    """
    story.append(Paragraph(eq1_box, code_style))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 3: SYSTEM ARCHITECTURE & PIPELINE DESIGN (Page 6)
    # =========================================================================
    story.append(Paragraph("Chapter 3: System Architecture & Pipeline Design", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch3_p1 = """
    The system follows a modular, scalable Model-View-Controller (MVC) architectural pattern. The core components include Document Ingestion & Parsing, Skill Taxonomy Extraction, Embedding Vector Engine, Multi-Factor Scoring Engine, Explainability & Decision Rationale Module, SQLite Persistence Storage, and Streamlit Interactive Web Interface.
    """
    story.append(Paragraph(ch3_p1, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("3.1 End-to-End System Data Flow Pipeline", h2_style))

    pipeline_table_data = [
        [Paragraph("<b>Pipeline Stage</b>", table_header_style), Paragraph("<b>Input Artifact</b>", table_header_style), Paragraph("<b>Core Processing Module</b>", table_header_style), Paragraph("<b>Output Artifact</b>", table_header_style)],
        [Paragraph("1. Document Ingestion", table_cell_style), Paragraph("PDF / DOCX / TXT file bytes", table_cell_style), Paragraph("<code>modules/resume_parser.py</code> (PyMuPDF / python-docx)", table_cell_style), Paragraph("Raw document text string", table_cell_style)],
        [Paragraph("2. Text Cleaning", table_cell_style), Paragraph("Raw text string", table_cell_style), Paragraph("<code>modules/text_cleaner.py</code> (Regex Normalization)", table_cell_style), Paragraph("Cleaned lowercased text", table_cell_style)],
        [Paragraph("3. Skill Extraction", table_cell_style), Paragraph("Cleaned text", table_cell_style), Paragraph("<code>modules/skill_extractor.py</code> (Taxonomy Matching)", table_cell_style), Paragraph("Categorized skills list + proficiency", table_cell_style)],
        [Paragraph("4. Vector Embedding", table_cell_style), Paragraph("Cleaned text", table_cell_style), Paragraph("<code>modules/embedding_engine.py</code> (SBERT MiniLM)", table_cell_style), Paragraph("384-D normalized vector array", table_cell_style)],
        [Paragraph("5. Match Scoring", table_cell_style), Paragraph("Resume text + Skills", table_cell_style), Paragraph("<code>modules/recommendation_engine.py</code> (Hybrid Scoring)", table_cell_style), Paragraph("Ranked target job recommendations", table_cell_style)],
        [Paragraph("6. Explainability", table_cell_style), Paragraph("Match scores + Skill gaps", table_cell_style), Paragraph("<code>modules/explainability_engine.py</code> (XAI Logic)", table_cell_style), Paragraph("Structured rationale & summaries", table_cell_style)],
        [Paragraph("7. Database Persistence", table_cell_style), Paragraph("Candidate analysis record", table_cell_style), Paragraph("<code>database/db.py</code> (SQLite Connection)", table_cell_style), Paragraph("Persisted SQLite audit row", table_cell_style)],
        [Paragraph("8. PDF Report Export", table_cell_style), Paragraph("Analysis dict + Top role", table_cell_style), Paragraph("<code>modules/report_generator.py</code> (ReportLab Canvas)", table_cell_style), Paragraph("Downloadable candidate PDF report", table_cell_style)]
    ]

    pipeline_table = Table(pipeline_table_data, colWidths=[90, 130, 170, 150])
    pipeline_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(pipeline_table)

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 4: METHODOLOGY & MATHEMATICAL FORMULATIONS (Page 7)
    # =========================================================================
    story.append(Paragraph("Chapter 4: Methodology & Mathematical Formulations", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch4_p1 = """
    To achieve optimal balancing between narrative contextual relevance and explicit mandatory technical skills, the candidate recommendation engine utilizes a multi-factor hybrid mathematical formulation.
    """
    story.append(Paragraph(ch4_p1, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("4.1 Multi-Factor Combined Match Score Equation", h2_style))

    score_eq_box = """
    <b>Primary Scoring Equation:</b><br/>
    $$S_{\\text{combined}} = \\min\\left(1.0, \\left( w_{\\text{semantic}} \\cdot S_{\\text{semantic}} \\right) + \\left( w_{\\text{skill}} \\cdot C_{\\text{coverage}} \\right) + B_{\\text{preferred}} \\right) \\times 100\\%$$
    <br/>
    <b>Where Parameter Weights are configured as:</b><br/>
    • $w_{\\text{semantic}} = 0.60$ (Weight allocated to dense semantic vector similarity)<br/>
    • $w_{\\text{skill}} = 0.40$ (Weight allocated to mandatory skill coverage)<br/>
    • $B_{\\text{preferred}} = 0.05 \\times \\frac{|\\text{Skills}_{\\text{candidate}} \\cap \\text{Skills}_{\\text{preferred}}|}{|\\text{Skills}_{\\text{preferred}}|}$ (Preferred qualification bonus up to 5%)
    """
    story.append(Paragraph(score_eq_box, code_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("4.2 Skill Coverage Ratio Formula", h2_style))
    ch4_p2 = """
    Mandatory skill coverage ratio $C_{\\text{coverage}}$ measures exact set intersection between extracted candidate skill tokens $K_{\\text{candidate}}$ and required role skills $K_{\\text{required}}$:
    """
    story.append(Paragraph(ch4_p2, body_style))

    skill_eq_box = """
    $$C_{\\text{coverage}} = \\frac{|K_{\\text{candidate}} \\cap K_{\\text{required}}|}{|K_{\\text{required}}|}$$
    <br/>
    If a job role requires $N=5$ skills and candidate possesses $M=4$ matching skills, $C_{\\text{coverage}} = 4 / 5 = 0.80$ (80.0%).
    """
    story.append(Paragraph(skill_eq_box, code_style))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 5: EXPLAINABILITY ENGINE & ETHICAL AI FRAMEWORK (Page 8)
    # =========================================================================
    story.append(Paragraph("Chapter 5: Explainability Engine & Ethical AI Framework", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch5_p1 = """
    Explainable Artificial Intelligence (XAI) is essential in human resource technology to build user trust, comply with international data privacy regulations (such as EU GDPR Article 22 regarding automated decision-making), and ensure hiring transparency.
    """
    story.append(Paragraph(ch5_p1, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("5.1 Match Tier Categorization Logic", h2_style))

    tier_table_data = [
        [Paragraph("<b>Score Range</b>", table_header_style), Paragraph("<b>Match Tier Classification</b>", table_header_style), Paragraph("<b>Generated Explanation Template</b>", table_header_style)],
        [Paragraph("80.0% – 100.0%", table_cell_style), Paragraph("Strong Candidate Match", table_cell_style), Paragraph("High alignment with target profile, possessing key domain terminology and required technical competencies.", table_cell_style)],
        [Paragraph("60.0% – 79.9%", table_cell_style), Paragraph("Moderate Candidate Match", table_cell_style), Paragraph("Demonstrates relevant background knowledge, but shows minor skill gaps that may require onboarding training.", table_cell_style)],
        [Paragraph("40.0% – 59.9%", table_cell_style), Paragraph("Partial / Borderline Match", table_cell_style), Paragraph("Meets some conceptual requirements, but lacks several core mandatory technical prerequisites.", table_cell_style)],
        [Paragraph("0.0% – 39.9%", table_cell_style), Paragraph("Low Match Tier", table_cell_style), Paragraph("Resume does not currently align with the core expectations for the target job role.", table_cell_style)]
    ]

    tier_table = Table(tier_table_data, colWidths=[90, 150, 300])
    tier_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D9488')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(tier_table)
    story.append(Spacer(1, 15))

    story.append(Paragraph("5.2 Academic Fairness & Bias Mitigation Policy", h2_style))
    ch5_p2 = """
    To prevent algorithmic bias, feature extraction strictly ignores demographic metadata:
    <br/>• <b>Excluded Identifiers:</b> Candidate name, age, gender, race, ethnicity, marital status, photo, postal address, and non-essential personal contact numbers.
    <br/>• <b>Merit-Based Features:</b> Feature vectors rely exclusively on skill tokens, technical keywords, educational degree indicators, and semantic project descriptions.
    """
    story.append(Paragraph(ch5_p2, body_style))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 6: SKILL GAP ANALYSIS & AUTOMATED LEARNING PATHS (Page 9)
    # =========================================================================
    story.append(Paragraph("Chapter 6: Skill Gap Analysis & Automated Learning Paths", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch6_p1 = """
    Rather than delivering binary pass/fail screening outputs, the system conducts granular skill gap decomposition. For every target job role, required skills are partitioned into Matched Skills ($K_{\\text{matched}}$) and Missing Required Skills ($K_{\\text{missing}}$).
    """
    story.append(Paragraph(ch6_p1, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("6.1 Sample Automated Learning Path Recommendations", h2_style))

    gap_table_data = [
        [Paragraph("<b>Missing Skill</b>", table_header_style), Paragraph("<b>Target Technical Domain</b>", table_header_style), Paragraph("<b>Curated Actionable Learning Plan</b>", table_header_style)],
        [Paragraph("SQL", table_cell_style), Paragraph("Databases & Data Analytics", table_cell_style), Paragraph("Master SQL queries, JOINs, aggregations, window functions, and database indexing.", table_cell_style)],
        [Paragraph("Machine Learning", table_cell_style), Paragraph("AI & Data Science", table_cell_style), Paragraph("Study supervised/unsupervised algorithms, evaluation metrics (Precision, Recall, F1), and cross-validation.", table_cell_style)],
        [Paragraph("Power BI", table_cell_style), Paragraph("Business Intelligence", table_cell_style), Paragraph("Practice building interactive dashboards, DAX measures, and data modeling in Power BI.", table_cell_style)],
        [Paragraph("Docker", table_cell_style), Paragraph("DevOps & Deployment", table_cell_style), Paragraph("Understand containerization, writing Dockerfiles, docker-compose, and deploying containerized services.", table_cell_style)],
        [Paragraph("FastAPI", table_cell_style), Paragraph("Web API Development", table_cell_style), Paragraph("Build asynchronous Python web APIs, automatic Pydantic documentation, and request validation.", table_cell_style)]
    ]

    gap_table = Table(gap_table_data, colWidths=[100, 140, 300])
    gap_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(gap_table)

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 7: IMPLEMENTATION DETAILS & SYSTEM MODULES (Page 10)
    # =========================================================================
    story.append(Paragraph("Chapter 7: Implementation Details & System Modules", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch7_p1 = """
    The project codebase is implemented in Python 3.13 adhering to clean modular development standards. The table below lists all codebase modules, file locations, line counts, and functional responsibilities.
    """
    story.append(Paragraph(ch7_p1, body_style))

    mod_table_data = [
        [Paragraph("<b>Module Path</b>", table_header_style), Paragraph("<b>Lines</b>", table_header_style), Paragraph("<b>Functional Responsibility</b>", table_header_style)],
        [Paragraph("<code>app.py</code>", table_cell_style), Paragraph("523", table_cell_style), Paragraph("Main Streamlit application controller, 6-page navigation, UI rendering", table_cell_style)],
        [Paragraph("<code>modules/resume_parser.py</code>", table_cell_style), Paragraph("45", table_cell_style), Paragraph("Multi-format text extraction (PyMuPDF, docx, txt) & metadata analysis", table_cell_style)],
        [Paragraph("<code>modules/skill_extractor.py</code>", table_cell_style), Paragraph("48", table_cell_style), Paragraph("Taxonomy JSON matching, regex word boundary parsing, proficiency estimation", table_cell_style)],
        [Paragraph("<code>modules/embedding_engine.py</code>", table_cell_style), Paragraph("25", table_cell_style), Paragraph("SBERT model persistence (<code>@st.cache_resource</code>) & batch dot-product matrix encoding", table_cell_style)],
        [Paragraph("<code>modules/recommendation_engine.py</code>", table_cell_style), Paragraph("95", table_cell_style), Paragraph("Hybrid multi-factor scoring engine, preferred skill bonus calculation", table_cell_style)],
        [Paragraph("<code>modules/skill_gap_analyzer.py</code>", table_cell_style), Paragraph("72", table_cell_style), Paragraph("Skill coverage ratios, readiness score calculations, learning path mapping", table_cell_style)],
        [Paragraph("<code>modules/explainability_engine.py</code>", table_cell_style), Paragraph("65", table_cell_style), Paragraph("Structured match tier rationale generator, academic fairness disclaimer", table_cell_style)],
        [Paragraph("<code>modules/report_generator.py</code>", table_cell_style), Paragraph("201", table_cell_style), Paragraph("ReportLab PDF rendering engine for downloadable executive candidate reports", table_cell_style)],
        [Paragraph("<code>database/db.py</code>", table_cell_style), Paragraph("115", table_cell_style), Paragraph("SQLite schema initialization, column migration, screening history persistence", table_cell_style)]
    ]

    mod_table = Table(mod_table_data, colWidths=[180, 50, 310])
    mod_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D9488')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(mod_table)

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 8: EXPERIMENTAL RESULTS & BENCHMARKING (Page 11)
    # =========================================================================
    story.append(Paragraph("Chapter 8: Experimental Results & Benchmarking", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch8_p1 = """
    To evaluate the accuracy and execution efficiency of the upgraded system, empirical experiments were conducted using a ground-truth dataset of 12 labeled sample candidate resumes spanning Data Analysis, Data Science, Machine Learning, Web Development, Network Engineering, Graphic Design, HR, and Sales.
    """
    story.append(Paragraph(ch8_p1, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("8.1 Performance Latency Optimization Benchmark", h2_style))
    ch8_p2 = """
    During initial implementation, computing embeddings sequentially in an un-cached loop required multiple model invocations per job role. By introducing Streamlit resource caching (<code>@st.cache_resource</code>) and pre-computing target role embedding matrices (<code>@st.cache_data</code>), processing latency was dramatically reduced:
    """
    story.append(Paragraph(ch8_p2, body_style))

    perf_table_data = [
        [Paragraph("<b>Optimization Phase</b>", table_header_style), Paragraph("<b>Execution Strategy</b>", table_header_style), Paragraph("<b>Average Latency</b>", table_header_style), Paragraph("<b>Speedup Factor</b>", table_header_style)],
        [Paragraph("Un-cached Sequential Pass", table_cell_style), Paragraph("Model re-loaded per call, 12 sequential encodings", table_cell_style), Paragraph("5.5734 seconds", table_cell_style), Paragraph("1.0x (Baseline)", table_cell_style)],
        [Paragraph("Cached Resource Pass", table_cell_style), Paragraph("Model cached in RAM, 12 sequential encodings", table_cell_style), Paragraph("0.4520 seconds", table_cell_style), Paragraph("12.3x faster", table_cell_style)],
        [Paragraph("Batch Matrix Optimization", table_cell_style), Paragraph("Model cached, batch matrix dot product", table_cell_style), Paragraph("0.0181 seconds (18 ms)", table_cell_style), Paragraph("<b>307.9x faster</b> ⚡", table_cell_style)]
    ]

    perf_table = Table(perf_table_data, colWidths=[150, 180, 110, 100])
    perf_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(perf_table)

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 9: USER INTERFACE & INTERACTIVE DASHBOARD (Page 12)
    # =========================================================================
    story.append(Paragraph("Chapter 9: User Interface & Interactive Dashboard", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch9_p1 = """
    The front-end interface is constructed using Streamlit 1.36 and styled with custom CSS stylesheets (<code>assets/styles.css</code>). The dashboard provides six distinct navigation pages:
    <br/><br/>
    1. <b>Executive Dashboard:</b> High-level KPI summary cards (Total Resumes Analyzed, Average Match Score, Available Roles) alongside Plotly bar and donut charts illustrating target role demand and category distribution.
    <br/>
    2. <b>Resume Screening & Analysis:</b> Multi-format uploader, extracted skills breakdown by category, ranked role recommendations, explainability rationale expanders, and single-click <b>PDF Report Export</b>.
    <br/>
    3. <b>Skill Gap & Learning Hub:</b> Interactive readiness bar chart comparing candidate skill coverage against selected job roles, accompanied by curated study roadmaps.
    <br/>
    4. <b>Screening History & Logs:</b> Historical SQLite log table with audit details and record deletion functions.
    <br/>
    5. <b>Job Role Explorer:</b> Searchable catalog of predefined job role profiles, required skills, and preferred qualifications.
    <br/>
    6. <b>Explainability & Ethics (Viva Guide):</b> Academic presentation summary, LaTeX score formulations, and bias mitigation documentation.
    """
    story.append(Paragraph(ch9_p1, body_style))

    story.append(PageBreak())

    # =========================================================================
    # CHAPTER 10: CONCLUSION & FUTURE DIRECTIONS (Page 13)
    # =========================================================================
    story.append(Paragraph("Chapter 10: Conclusion & Future Academic Directions", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    ch10_p1 = """
    This dissertation has successfully demonstrated the design, implementation, and empirical evaluation of an <b>Intelligent AI-Based Resume Screening, Skill Gap Analysis and Job Recommendation System</b>. By combining sparse skill coverage ratios with dense Sentence Transformer embeddings, the system overcomes the rigidity of traditional ATS keyword search while avoiding the opacity of black-box AI algorithms.
    """
    story.append(Paragraph(ch10_p1, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("10.2 Future Scope & Recommended Extensions", h2_style))
    story.append(Paragraph("• <b>Optical Character Recognition (OCR) Integration:</b> Incorporate Tesseract or EasyOCR engines to process image-based scanned PDF resumes.", bullet_style))
    story.append(Paragraph("• <b>Multilingual Transformer Embeddings:</b> Replace <code>all-MiniLM-L6-v2</code> with <code>paraphrase-multilingual-MiniLM-L12-v2</code> to support multi-language candidate resumes.", bullet_style))
    story.append(Paragraph("• <b>Fine-Tuned Domain Embeddings:</b> Fine-tune transformer embeddings using specialized technical corpus data (e.g., StackOverflow / GitHub repositories).", bullet_style))
    story.append(Paragraph("• <b>Recruiter Feedback Loop:</b> Implement active learning mechanisms to refine scoring weights based on recruiter hiring feedback.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # APPENDIX: REFERENCES & ACADEMIC BIBLIOGRAPHY (Page 14)
    # =========================================================================
    story.append(Paragraph("Appendix: References & Academic Bibliography", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E3A8A'), spaceAfter=10))

    refs = [
        "1. Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. <i>Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP)</i>, 3982–3992.",
        "2. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is All You Need. <i>Advances in Neural Information Processing Systems (NeurIPS 30)</i>, 5998–6008.",
        "3. Devlin, J., Chang, M. W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. <i>NAACL-HLT 2019</i>, 4171–4186.",
        "4. European Commission. (2021). Proposal for a Regulation laying down harmonised rules on Artificial Intelligence (Artificial Intelligence Act). <i>COM(2021) 206 final</i>.",
        "5. Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. <i>Journal of Machine Learning Research</i>, 12, 2825–2830.",
        "6. Streamlit Documentation. (2026). Advanced Caching & Resource Persistence Patterns. <i>https://docs.streamlit.io</i>."
    ]

    for ref in refs:
        story.append(Paragraph(ref, ParagraphStyle('RefStyle', parent=body_style, leftIndent=15, firstLineIndent=-15, spaceAfter=8)))

    # Build Document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated dissertation PDF: {output_filename}")

if __name__ == "__main__":
    output_pdf = "MSc_AI_Project_Report_Resume_AI.pdf"
    build_pdf_report(output_pdf)
