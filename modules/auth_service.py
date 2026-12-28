import requests
import streamlit as st
from config.firebase_config import get_web_api_key, is_firebase_available
from firebase_admin import auth as admin_auth

def register_user(email: str, password: str, display_name: str = "") -> tuple[bool, str, dict]:
    """
    Registers a new user using Firebase Auth REST API or Firebase Admin SDK.
    Returns (success: bool, message: str, user_data: dict).
    """
    api_key = get_web_api_key()
    
    if api_key and api_key != "YOUR_FIREBASE_WEB_API_KEY_HERE":
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={api_key}"
        payload = {
            "email": email,
            "password": password,
            "returnSecureToken": True
        }
        try:
            response = requests.post(url, json=payload, timeout=10)
            data = response.json()
            if response.status_code == 200:
                uid = data["localId"]
                if is_firebase_available() and display_name:
                    try:
                        admin_auth.update_user(uid, display_name=display_name)
                    except Exception:
                        pass
                user_info = {
                    "uid": uid,
                    "email": email,
                    "display_name": display_name or email.split("@")[0],
                    "id_token": data["idToken"],
                    "refresh_token": data["refreshToken"]
                }
                return True, "Account successfully created in Firebase!", user_info
            else:
                error_msg = data.get("error", {}).get("message", "Registration failed.")
                return False, f"Firebase Registration Error: {error_msg}", {}
        except Exception as e:
            return False, f"Network error during registration: {e}", {}
            
    # Local fallback mode if Firebase Web API key is unconfigured
    elif is_firebase_available():
        try:
            user = admin_auth.create_user(email=email, password=password, display_name=display_name)
            user_info = {
                "uid": user.uid,
                "email": email,
                "display_name": display_name or email.split("@")[0],
                "id_token": "admin_sdk_token",
                "refresh_token": "admin_sdk_refresh"
            }
            return True, "Account created in Firebase Admin!", user_info
        except Exception as e:
            return False, f"Admin Auth Error: {e}", {}
    else:
        # Offline local mode for testing without credentials
        user_info = {
            "uid": f"local_{abs(hash(email))}",
            "email": email,
            "display_name": display_name or email.split("@")[0],
            "id_token": "offline_local_token",
            "refresh_token": "offline_local_refresh"
        }
        return True, "Logged in via Offline Local Mode", user_info

def login_user(email: str, password: str) -> tuple[bool, str, dict]:
    """
    Authenticates an existing user using Firebase Auth REST API.
    Returns (success: bool, message: str, user_data: dict).
    """
    api_key = get_web_api_key()
    
    if api_key and api_key != "YOUR_FIREBASE_WEB_API_KEY_HERE":
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}"
        payload = {
            "email": email,
            "password": password,
            "returnSecureToken": True
        }
        try:
            response = requests.post(url, json=payload, timeout=10)
            data = response.json()
            if response.status_code == 200:
                uid = data["localId"]
                display_name = email.split("@")[0]
                if is_firebase_available():
                    try:
                        user_rec = admin_auth.get_user(uid)
                        if user_rec.display_name:
                            display_name = user_rec.display_name
                    except Exception:
                        pass
                        
                user_info = {
                    "uid": uid,
                    "email": email,
                    "display_name": display_name,
                    "id_token": data["idToken"],
                    "refresh_token": data["refreshToken"]
                }
                return True, "Successfully logged in via Firebase Auth!", user_info
            else:
                error_msg = data.get("error", {}).get("message", "Invalid login credentials.")
                return False, f"Firebase Login Error: {error_msg}", {}
        except Exception as e:
            return False, f"Network error during login: {e}", {}
            
    else:
        # Offline local mode
        user_info = {
            "uid": f"local_{abs(hash(email))}",
            "email": email,
            "display_name": email.split("@")[0],
            "id_token": "offline_local_token",
            "refresh_token": "offline_local_refresh"
        }
        return True, "Logged in via Offline Local Mode", user_info

def get_current_user():
    return st.session_state.get("authenticated_user", None)

def logout_user():
    if "authenticated_user" in st.session_state:
        del st.session_state["authenticated_user"]
