import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from modules.firebase_service import save_user_analysis, get_user_analyses

def test_user_data_isolation():
    print("==================================================")
    print("PHASE 7: USER DATA ISOLATION & SECURITY TEST")
    print("==================================================")
    
    user_a_uid = "user_a_alpha_123"
    user_b_uid = "user_b_beta_456"
    
    # 1. Create analysis under User A
    payload_a = {
        "file_name": "User_A_Data_Scientist_Resume.pdf",
        "skills": [{"skill": "Python", "category": "Programming"}],
        "results": [{"role_name": "Data Scientist", "category": "AI/ML", "combined_score": 88.0, "matching_skills": ["Python"], "missing_skills": []}]
    }
    save_user_analysis(user_a_uid, payload_a["file_name"], f"resumes/{user_a_uid}/resume.pdf", payload_a)
    
    # 2. Create analysis under User B
    payload_b = {
        "file_name": "User_B_Web_Developer_Resume.pdf",
        "skills": [{"skill": "JavaScript", "category": "Programming"}],
        "results": [{"role_name": "Backend Developer", "category": "Software", "combined_score": 75.0, "matching_skills": ["JavaScript"], "missing_skills": []}]
    }
    save_user_analysis(user_b_uid, payload_b["file_name"], f"resumes/{user_b_uid}/resume.pdf", payload_b)
    
    # 3. Fetch history for User A
    history_a = get_user_analyses(user_a_uid)
    files_a = [item.get("file_name") for item in history_a]
    
    # 4. Fetch history for User B
    history_b = get_user_analyses(user_b_uid)
    files_b = [item.get("file_name") for item in history_b]
    
    # 5. Verify Isolation
    user_a_sees_b = payload_b["file_name"] in files_a
    user_b_sees_a = payload_a["file_name"] in files_b
    
    print(f"User A ({user_a_uid}) retrieved {len(history_a)} records.")
    print(f"User B ({user_b_uid}) retrieved {len(history_b)} records.")
    
    if not user_a_sees_b and not user_b_sees_a:
        print("\n[OK] SECURITY TEST PASSED: User A cannot see User B's data, and User B cannot see User A's data!")
    else:
        print("\n[FAIL] SECURITY TEST FAILED: Data leak detected between users!")
        
    print("==================================================")

if __name__ == "__main__":
    test_user_data_isolation()
