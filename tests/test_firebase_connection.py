import sys
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from config.firebase_config import is_firebase_available, get_firestore_db, get_web_api_key

def test_firebase_connectivity():
    print("==================================================")
    print("FIREBASE CONNECTIVITY DIAGNOSTIC TEST")
    print("==================================================")
    
    web_key = get_web_api_key()
    status_key = f"[OK] LOADED ({web_key[:8]}...)" if web_key else "[MISSING] (Check .env file)"
    print(f"1. Firebase Web API Key: {status_key}")
    
    firebase_active = is_firebase_available()
    status_sdk = "[OK] CONNECTED" if firebase_active else "[UNCONFIGURED] (Requires config/firebase_credentials.json)"
    print(f"2. Firebase Admin SDK Status: {status_sdk}")
    
    db = get_firestore_db()
    if db:
        try:
            print("3. Cloud Firestore Client: [OK] ACTIVE")
            print("   Testing Firestore read/write permissions...")
            test_doc = db.collection("system_test").document("ping")
            test_doc.set({"status": "connected"}, merge=True)
            print("   [OK] Firestore Access Successful!")
        except Exception as e:
            print(f"   [NOTICE] Firestore Notice: {e}")
    else:
        print("3. Cloud Firestore Client: [LOCAL MODE] SQLite operational")
        
    print("==================================================")

if __name__ == "__main__":
    test_firebase_connectivity()
