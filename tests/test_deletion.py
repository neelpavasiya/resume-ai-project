import os
import pytest
from pathlib import Path
from modules.firebase_service import save_user_analysis, get_user_analyses, delete_user_analysis
from modules.firebase_storage import upload_resume_to_storage, delete_resume_from_storage

def test_user_analysis_and_storage_deletion():
    test_uid = "test_deletion_user_999"
    test_filename = "deletion_sample_resume.pdf"
    sample_bytes = b"%PDF-1.4 sample content for deletion test"

    # 1. Upload sample resume to storage
    upload_success, storage_path, download_url = upload_resume_to_storage(
        uid=test_uid,
        file_name=test_filename,
        file_bytes=sample_bytes
    )
    assert upload_success is True
    assert storage_path != ""

    # 2. Save sample analysis record
    sample_analysis = {
        "resume_id": 999,
        "skills": [{"skill": "Python", "category": "Programming"}],
        "education": ["B.Sc Computer Science"],
        "results": [{
            "role_name": "Software Engineer",
            "category": "Software",
            "combined_score": 85.0,
            "semantic_score": 88.0,
            "skill_coverage": 82.0,
            "matching_skills": ["Python"],
            "missing_skills": ["Docker"],
            "explanation": {"overall_summary": "Strong technical alignment."}
        }]
    }

    save_success, analysis_id = save_user_analysis(
        uid=test_uid,
        file_name=test_filename,
        storage_path=storage_path,
        analysis_result=sample_analysis
    )
    assert save_success is True
    assert analysis_id is not None

    # 3. Retrieve user analyses to confirm it exists
    user_analyses = get_user_analyses(uid=test_uid)
    found = any(item.get("id") == analysis_id or item.get("file_name") == test_filename for item in user_analyses)
    assert found is True

    # 4. Perform Deletion
    del_storage_result = delete_resume_from_storage(storage_path)
    assert del_storage_result is True

    del_firestore_result = delete_user_analysis(test_uid, analysis_id)
    assert del_firestore_result is True

    # 5. Verify cleanup
    updated_analyses = get_user_analyses(uid=test_uid)
    deleted_found = any(item.get("id") == analysis_id for item in updated_analyses)
    assert deleted_found is False

    # Check local path if stored locally
    if not storage_path.startswith("resumes/"):
        assert not os.path.exists(storage_path)
