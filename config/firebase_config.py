import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

# Load environment variables from .env file
BASE_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = BASE_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

import firebase_admin
from firebase_admin import credentials, firestore, storage, auth

_firebase_initialized = False

def initialize_firebase() -> bool:
    """
    Initializes Firebase Admin SDK safely using service account credentials JSON file or environment variables.
    Returns True if successfully connected to Firebase, or False if offline / unconfigured.
    """
    global _firebase_initialized
    if _firebase_initialized or len(firebase_admin._apps) > 0:
        _firebase_initialized = True
        return True

    try:
        key_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_KEY_PATH", str(BASE_DIR / "config" / "firebase_credentials.json"))
        storage_bucket = os.getenv("FIREBASE_STORAGE_BUCKET", "")

        cred = None

        if Path(key_path).exists():
            cred = credentials.Certificate(key_path)
        elif "firebase" in st.secrets and "service_account" in st.secrets["firebase"]:
            cred = credentials.Certificate(dict(st.secrets["firebase"]["service_account"]))

        if cred:
            config = {}
            if storage_bucket:
                config["storageBucket"] = storage_bucket

            firebase_admin.initialize_app(cred, config)
            _firebase_initialized = True
            return True
        else:
            return False
    except Exception as e:
        print(f"[Firebase Config] Initialization warning: {e}")
        return False

def is_firebase_available() -> bool:
    return initialize_firebase()

def get_firestore_db():
    if initialize_firebase():
        try:
            return firestore.client()
        except Exception:
            return None
    return None

def get_storage_bucket():
    if initialize_firebase():
        try:
            bucket_name = os.getenv("FIREBASE_STORAGE_BUCKET", "")
            return storage.bucket(bucket_name if bucket_name else None)
        except Exception:
            return None
    return None

def get_web_api_key() -> str:
    key = os.getenv("FIREBASE_WEB_API_KEY", "")
    if not key and "firebase" in st.secrets:
        key = st.secrets["firebase"].get("web_api_key", "")
    return key
