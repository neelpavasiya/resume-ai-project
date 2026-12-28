import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from modules.firebase_storage import upload_resume_to_storage

def test_storage_upload():
    print("==================================================")
    print("FIREBASE STORAGE INGESTION TEST")
    print("==================================================")
    
    dummy_uid = "test_user_123"
    dummy_filename = "sample_resume.txt"
    dummy_bytes = b"Python SQL Data Analysis Resume Content"
    
    ok, path_or_msg, url = upload_resume_to_storage(dummy_uid, dummy_filename, dummy_bytes)
    print(f"1. Upload Status: {'[OK] SUCCESS' if ok else '[FAIL] FAILED'}")
    print(f"   Target Path: {path_or_msg}")
    print(f"   Reference URI: {url}")
    print("==================================================")

if __name__ == "__main__":
    test_storage_upload()
