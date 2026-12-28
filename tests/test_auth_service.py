import sys
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from modules.auth_service import register_user, login_user

def test_auth_flow():
    print("==================================================")
    print("FIREBASE AUTHENTICATION FLOW TEST")
    print("==================================================")
    
    # Generate random test user
    rand_id = random.randint(1000, 9999)
    test_email = f"testuser_{rand_id}@example.com"
    test_pass = "TestPassword123!"
    
    print(f"Testing Registration for: {test_email}")
    reg_ok, reg_msg, reg_user = register_user(test_email, test_pass, "Test User")
    print(f"1. Registration Result: {'[OK] SUCCESS' if reg_ok else '[FAIL] FAILED'}")
    print(f"   Message: {reg_msg}")
    if reg_ok:
        print(f"   Generated Firebase UID: {reg_user.get('uid')}")
        
        print("\nTesting Login for registered account...")
        log_ok, log_msg, log_user = login_user(test_email, test_pass)
        print(f"2. Login Result: {'[OK] SUCCESS' if log_ok else '[FAIL] FAILED'}")
        print(f"   Message: {log_msg}")
        print(f"   Authenticated UID: {log_user.get('uid')}")
        
    print("==================================================")

if __name__ == "__main__":
    test_auth_flow()
