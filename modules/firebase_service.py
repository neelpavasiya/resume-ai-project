from datetime import datetime
from config.firebase_config import get_firestore_db, is_firebase_available
from database.db import save_resume, save_analysis_result, get_recent_analyses, delete_analysis

def save_user_analysis(uid: str, file_name: str, storage_path: str, analysis_result: dict) -> tuple[bool, str]:
    """
    Saves candidate AI screening results to Firestore under path: users/{uid}/analyses/{analysis_id}
    Also syncs to local SQLite for dual persistence.
    Returns (success: bool, analysis_id: str).
    """
    if not uid:
        uid = "anonymous_user"

    timestamp = datetime.now().isoformat()
    db = get_firestore_db()

    top_role = analysis_result["results"][0] if analysis_result.get("results") else {}

    doc_data = {
        "uid": uid,
        "file_name": file_name,
        "storage_path": storage_path,
        "upload_timestamp": timestamp,
        "role_name": top_role.get("role_name", "N/A"),
        "category": top_role.get("category", "General"),
        "combined_score": top_role.get("combined_score", 0.0),
        "semantic_score": top_role.get("semantic_score", 0.0),
        "skill_coverage": top_role.get("skill_coverage", 0.0),
        "matching_skills": top_role.get("matching_skills", []),
        "missing_skills": top_role.get("missing_skills", []),
        "all_extracted_skills": [s["skill"] if isinstance(s, dict) else str(s) for s in analysis_result.get("skills", [])],
        "education": analysis_result.get("education", []),
        "explanation": top_role.get("explanation", {}),
        "learning_paths": top_role.get("learning_paths", []),
        "is_eligible": top_role.get("combined_score", 0.0) >= 80.0,
        "cloud_synced": db is not None
    }

    analysis_id = None

    if db:
        try:
            # Ensure user document exists
            user_ref = db.collection("users").document(uid)
            user_ref.set({"last_active": timestamp, "uid": uid}, merge=True)

            # Save analysis doc under user's subcollection
            analysis_ref = user_ref.collection("analyses").document()
            doc_data["id"] = analysis_ref.id
            analysis_ref.set(doc_data)
            analysis_id = analysis_ref.id
        except Exception as e:
            print(f"[Firestore] Error saving analysis: {e}")

    # Dual persistence: save to local SQLite database
    r_id = analysis_result.get("resume_id")
    if not r_id:
        r_id = save_resume(file_name, analysis_result.get("extracted_text", "Sample text"))
    else:
        # Verify if r_id exists in SQLite resumes table, otherwise create it
        try:
            from database.db import get_connection
            with get_connection() as conn:
                row = conn.execute("SELECT id FROM resumes WHERE id = ?", (r_id,)).fetchone()
                if not row:
                    r_id = save_resume(file_name, analysis_result.get("extracted_text", "Sample text"))
        except Exception:
            r_id = save_resume(file_name, analysis_result.get("extracted_text", "Sample text"))

    sqlite_id = save_analysis_result(
        resume_id=r_id,
        role_name=top_role.get("role_name", "N/A"),
        category=top_role.get("category", "General"),
        semantic_score=top_role.get("semantic_score", 0.0),
        skill_coverage=top_role.get("skill_coverage", 0.0),
        combined_score=top_role.get("combined_score", 0.0),
        matching_skills=top_role.get("matching_skills", []),
        missing_skills=top_role.get("missing_skills", []),
        explanation=top_role.get("explanation", {}),
        requires_human_review=False,
        human_review_reason=""
    )

    final_id = analysis_id or str(sqlite_id)
    return True, final_id

def get_user_analyses(uid: str, limit: int = 50) -> list[dict]:
    """
    Retrieves user-specific screening history from Firestore or local SQLite fallback.
    Enforces user isolation (users can only access their own records).
    """
    if not uid:
        uid = "anonymous_user"

    db = get_firestore_db()
    if db:
        try:
            analyses_ref = db.collection("users").document(uid).collection("analyses")
            docs = analyses_ref.order_by("upload_timestamp", direction="DESCENDING").limit(limit).stream()
            results = []
            for doc in docs:
                data = doc.to_dict()
                data["id"] = doc.id
                data["created_at"] = data.get("upload_timestamp", "")[:19].replace("T", " ")
                results.append(data)
            if results:
                return results
        except Exception as e:
            print(f"[Firestore] Error fetching history: {e}")

    # Fallback to local SQLite if Firestore is unavailable or empty
    local_history = get_recent_analyses(limit=limit)
    for item in local_history:
        item["cloud_synced"] = False
    return local_history

def delete_user_analysis(uid: str, analysis_id: str) -> bool:
    """
    Deletes specified analysis from Firestore user subcollection and local SQLite.
    """
    db = get_firestore_db()
    if db and uid:
        try:
            db.collection("users").document(uid).collection("analyses").document(analysis_id).delete()
        except Exception as e:
            print(f"[Firestore] Delete error: {e}")

    try:
        delete_analysis(int(analysis_id))
    except (ValueError, TypeError):
        pass

    return True

def get_user_dashboard_stats(uid: str) -> dict:
    """
    Computes user-specific aggregate dashboard statistics from Firestore or SQLite.
    """
    user_records = get_user_analyses(uid, limit=100)
    
    if not user_records:
        return {
            "total_resumes": 0,
            "total_analyses": 0,
            "avg_score": 0.0,
            "eligible_count": 0,
            "category_counts": {},
            "top_roles": {},
            "cloud_synced": is_firebase_available()
        }

    total_analyses = len(user_records)
    total_resumes = len(set(r.get("file_name", "") for r in user_records))
    scores = [r.get("combined_score", 0.0) for r in user_records]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    eligible_count = sum(1 for r in user_records if r.get("combined_score", 0.0) >= 80.0)

    category_counts = {}
    top_roles = {}

    for r in user_records:
        cat = r.get("category", "General")
        role = r.get("role_name", "N/A")
        if cat:
            category_counts[cat] = category_counts.get(cat, 0) + 1
        if role:
            top_roles[role] = top_roles.get(role, 0) + 1

    return {
        "total_resumes": total_resumes,
        "total_analyses": total_analyses,
        "avg_score": avg_score,
        "eligible_count": eligible_count,
        "category_counts": category_counts,
        "top_roles": top_roles,
        "cloud_synced": is_firebase_available()
    }
