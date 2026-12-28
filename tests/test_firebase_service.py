import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from modules.firebase_service import save_user_analysis, get_user_analyses, get_user_dashboard_stats

def test_firestore_service():
    print("==================================================")
    print("FIRESTORE SERVICE DATA PERSISTENCE TEST")
    print("==================================================")
    
    test_uid = "test_user_789"
    test_payload = {
        "file_name": "sample_resume.pdf",
        "skills": [{"skill": "Python", "category": "Programming"}],
        "education": ["BSc Data Science"],
        "results": [
            {
                "role_name": "Data Analyst",
                "category": "Analytics",
                "combined_score": 85.5,
                "semantic_score": 80.0,
                "skill_coverage": 90.0,
                "matching_skills": ["Python", "SQL"],
                "missing_skills": ["Tableau"],
                "explanation": {"summary": "Strong qualification fit."},
                "learning_paths": []
            }
        ]
    }
    
    ok, analysis_id = save_user_analysis(test_uid, "sample_resume.pdf", "resumes/test/sample.pdf", test_payload)
    print(f"1. Save Analysis Status: {'[OK] SUCCESS' if ok else '[FAIL] FAILED'}")
    print(f"   Generated Analysis ID: {analysis_id}")
    
    history = get_user_analyses(test_uid)
    print(f"2. History Retrieval: [OK] Retrieved {len(history)} records for user {test_uid}")
    
    stats = get_user_dashboard_stats(test_uid)
    print(f"3. Dashboard Stats: Total Resumes: {stats['total_resumes']}, Avg Score: {stats['avg_score']}%")
    print("==================================================")

if __name__ == "__main__":
    test_firestore_service()
