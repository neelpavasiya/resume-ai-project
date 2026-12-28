import sqlite3
import json
from pathlib import Path
from config.settings import DATABASE_PATH

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_name TEXT NOT NULL,
            extracted_text TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS analysis_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER NOT NULL,
            role_name TEXT NOT NULL,
            category TEXT DEFAULT '',
            semantic_score REAL NOT NULL,
            skill_coverage REAL NOT NULL,
            combined_score REAL NOT NULL,
            matching_skills_json TEXT DEFAULT '[]',
            missing_skills_json TEXT DEFAULT '[]',
            explanation_json TEXT DEFAULT '{}',
            requires_human_review INTEGER DEFAULT 0,
            human_review_reason TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(resume_id) REFERENCES resumes(id)
        );
        ''')
        
        # Check for missing columns in existing database to ensure seamless migration
        cursor = conn.execute("PRAGMA table_info(analysis_results)")
        columns = [row["name"] for row in cursor.fetchall()]
        
        missing_cols = {
            "category": "TEXT DEFAULT ''",
            "matching_skills_json": "TEXT DEFAULT '[]'",
            "missing_skills_json": "TEXT DEFAULT '[]'",
            "explanation_json": "TEXT DEFAULT '{}'",
            "requires_human_review": "INTEGER DEFAULT 0",
            "human_review_reason": "TEXT DEFAULT ''"
        }
        
        for col_name, col_def in missing_cols.items():
            if col_name not in columns:
                conn.execute(f"ALTER TABLE analysis_results ADD COLUMN {col_name} {col_def}")
                
        conn.commit()

def save_resume(file_name, extracted_text):
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO resumes(file_name, extracted_text) VALUES (?, ?)",
            (file_name, extracted_text)
        )
        conn.commit()
        return cursor.lastrowid

def save_analysis_result(resume_id, role_name, category, semantic_score, skill_coverage, combined_score,
                         matching_skills, missing_skills, explanation, requires_human_review, human_review_reason):
    with get_connection() as conn:
        cursor = conn.execute(
            '''
            INSERT INTO analysis_results (
                resume_id, role_name, category, semantic_score, skill_coverage, combined_score,
                matching_skills_json, missing_skills_json, explanation_json, requires_human_review, human_review_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                resume_id,
                role_name,
                category,
                float(semantic_score),
                float(skill_coverage),
                float(combined_score),
                json.dumps(matching_skills),
                json.dumps(missing_skills),
                json.dumps(explanation),
                1 if requires_human_review else 0,
                human_review_reason
            )
        )
        conn.commit()
        return cursor.lastrowid

def get_recent_analyses(limit=50):
    with get_connection() as conn:
        cursor = conn.execute(
            '''
            SELECT a.*, r.file_name, r.extracted_text
            FROM analysis_results a
            JOIN resumes r ON a.resume_id = r.id
            ORDER BY a.created_at DESC
            LIMIT ?
            ''',
            (limit,)
        )
        rows = cursor.fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["matching_skills"] = json.loads(item.get("matching_skills_json") or "[]")
            item["missing_skills"] = json.loads(item.get("missing_skills_json") or "[]")
            item["explanation"] = json.loads(item.get("explanation_json") or "{}")
            results.append(item)
        return results

def delete_analysis(analysis_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM analysis_results WHERE id = ?", (analysis_id,))
        conn.commit()

def get_dashboard_stats():
    with get_connection() as conn:
        total_resumes = conn.execute("SELECT COUNT(DISTINCT resume_id) FROM analysis_results").fetchone()[0]
        total_analyses = conn.execute("SELECT COUNT(*) FROM analysis_results").fetchone()[0]
        avg_score_row = conn.execute("SELECT AVG(combined_score) FROM analysis_results").fetchone()[0]
        avg_score = round(avg_score_row, 2) if avg_score_row else 0.0
        
        human_review_count = conn.execute("SELECT COUNT(*) FROM analysis_results WHERE requires_human_review = 1").fetchone()[0]
        
        # Category distribution
        cat_rows = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM analysis_results WHERE category != '' GROUP BY category ORDER BY cnt DESC"
        ).fetchall()
        category_counts = {r["category"]: r["cnt"] for r in cat_rows}
        
        # Top roles matched
        role_rows = conn.execute(
            "SELECT role_name, COUNT(*) as cnt FROM analysis_results GROUP BY role_name ORDER BY cnt DESC LIMIT 5"
        ).fetchall()
        top_roles = {r["role_name"]: r["cnt"] for r in role_rows}
        
        return {
            "total_resumes": total_resumes,
            "total_analyses": total_analyses,
            "avg_score": avg_score,
            "human_review_count": human_review_count,
            "category_counts": category_counts,
            "top_roles": top_roles
        }
