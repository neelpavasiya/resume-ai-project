import pytest
from modules.resume_parser import extract_resume_text
from modules.skill_extractor import extract_skills
from modules.recommendation_engine import recommend_roles
from modules.firebase_storage import upload_resume_to_storage, delete_resume_from_storage
from modules.firebase_service import save_user_analysis, get_user_analyses, delete_user_analysis, get_user_dashboard_stats
from modules.report_generator import generate_pdf_report

def test_end_to_end_user_workflow_regression():
    """
    Phase 10 Master Regression Test:
    Simulates complete candidate pipeline:
    Resume Upload -> NLP Extraction -> AI Scoring -> Firestore / Storage Persistence -> PDF Export -> Isolation & Cleanup.
    """
    test_uid = "regression_user_777"
    file_name = "regression_test_cv.txt"
    sample_cv_text = """
    Jane Doe
    Data Scientist & Machine Learning Engineer
    Skills: Python, SQL, Pandas, NumPy, Machine Learning, Scikit-learn, TensorFlow, Statistics, Git.
    Experience: Developed predictive AI models and data analysis pipelines using Python and SQL.
    Education: M.Sc in Artificial Intelligence.
    """
    sample_bytes = sample_cv_text.encode("utf-8")

    # 1. Parsing & Extraction Verification
    extracted_text = extract_resume_text(file_name, sample_bytes)
    assert "Jane Doe" in extracted_text
    assert "Machine Learning" in extracted_text

    skills = extract_skills(extracted_text)
    skill_names = [s["skill"].lower() for s in skills]
    assert "python" in skill_names
    assert "sql" in skill_names

    # 2. Recommendation Engine Scoring Verification
    results = recommend_roles(extracted_text, skills)
    assert len(results) > 0
    top_role = results[0]
    assert "role_name" in top_role
    assert "combined_score" in top_role
    assert top_role["combined_score"] > 0.0

    # 3. Cloud Storage Upload Verification
    upload_success, storage_path, download_url = upload_resume_to_storage(
        uid=test_uid,
        file_name=file_name,
        file_bytes=sample_bytes
    )
    assert upload_success is True
    assert storage_path != ""

    # 4. Firestore / Dual Persistence Verification
    analysis_payload = {
        "resume_id": 777,
        "extracted_text": extracted_text,
        "skills": skills,
        "education": ["M.Sc in Artificial Intelligence"],
        "results": results
    }

    save_success, analysis_id = save_user_analysis(
        uid=test_uid,
        file_name=file_name,
        storage_path=storage_path,
        analysis_result=analysis_payload
    )
    assert save_success is True
    assert analysis_id is not None

    # 5. User History & Dashboard Aggregation Verification
    history = get_user_analyses(uid=test_uid)
    assert len(history) >= 1
    found_item = history[0]
    assert found_item["file_name"] == file_name

    stats = get_user_dashboard_stats(uid=test_uid)
    assert stats["total_analyses"] >= 1
    assert stats["avg_score"] >= 0.0

    # 6. PDF Report Generation Verification
    pdf_bytes = generate_pdf_report(
        analysis_data=analysis_payload,
        top_role=top_role
    )
    assert pdf_bytes is not None
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")

    # 7. Cleanup & Purge Verification
    del_storage = delete_resume_from_storage(storage_path)
    assert del_storage is True

    del_firestore = delete_user_analysis(test_uid, analysis_id)
    assert del_firestore is True
