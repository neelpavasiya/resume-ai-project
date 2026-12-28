from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "resume_ai.db"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
MAX_FILE_SIZE_MB = 5
TOP_RECOMMENDATIONS = 5
SEMANTIC_WEIGHT = 0.60
SKILL_WEIGHT = 0.40
