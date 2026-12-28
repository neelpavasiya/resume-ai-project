import os
from datetime import datetime
from pathlib import Path
from config.firebase_config import get_storage_bucket, is_firebase_available

def upload_resume_to_storage(uid: str, file_name: str, file_bytes: bytes) -> tuple[bool, str, str]:
    """
    Uploads candidate resume file to Firebase Storage under path: resumes/{uid}/{timestamp}_{file_name}.
    Returns (success: bool, storage_path: str, download_url: str).
    """
    if not uid:
        uid = "anonymous_user"

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_filename = Path(file_name).name
    storage_path = f"resumes/{uid}/{timestamp}_{clean_filename}"

    bucket = get_storage_bucket()
    if bucket:
        try:
            blob = bucket.blob(storage_path)
            blob.metadata = {
                "owner_uid": uid,
                "original_filename": file_name,
                "upload_time": datetime.now().isoformat()
            }
            blob.upload_from_string(file_bytes, content_type="application/octet-stream")
            
            download_url = f"gs://{bucket.name}/{storage_path}"
            return True, storage_path, download_url
        except Exception as e:
            print(f"[Firebase Storage] Upload error: {e}")
            return False, f"Storage upload failed: {e}", ""
    else:
        # Fallback local path saving if Cloud Storage Bucket is not yet initialized
        local_dir = Path(__file__).resolve().parents[1] / "data" / "user_uploads" / uid
        local_dir.mkdir(parents=True, exist_ok=True)
        local_path = local_dir / f"{timestamp}_{clean_filename}"
        with open(local_path, "wb") as f:
            f.write(file_bytes)
        return True, str(local_path), f"file://{local_path}"

def delete_resume_from_storage(storage_path: str) -> bool:
    """
    Deletes specified resume file from Firebase Storage or local upload folder.
    """
    bucket = get_storage_bucket()
    if bucket and storage_path.startswith("resumes/"):
        try:
            blob = bucket.blob(storage_path)
            if blob.exists():
                blob.delete()
            return True
        except Exception:
            return False
    elif Path(storage_path).exists():
        try:
            Path(storage_path).unlink()
            return True
        except Exception:
            return False
    return True
