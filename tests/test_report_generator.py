from modules.report_generator import generate_pdf_report

def test_generate_pdf_report():
    analysis = {
        "file_name": "sample_resume.txt",
        "skills": [{"skill": "Python", "category": "Programming"}]
    }
    top_role = {
        "role_name": "Data Analyst",
        "combined_score": 82.5,
        "semantic_score": 80.0,
        "skill_coverage": 85.0,
        "explanation": {"summary": "Strong candidate match."},
        "matching_skills": ["Python", "SQL"],
        "missing_skills": ["Tableau"],
        "learning_paths": [{"skill": "Tableau", "recommendation": "Learn Tableau calculated fields."}],
        "requires_human_review": False
    }
    pdf_bytes = generate_pdf_report(analysis, top_role)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
