"""Central configuration, candidate profile, and shared logging setup."""

from __future__ import annotations

import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TRACKER_PATH = BASE_DIR / "Mumbai_Job_Tracker.xlsx"
RESUME_PATH = BASE_DIR / "Neel_Pavasiya_Resume.pdf"
CHROME_PROFILE_DIR = BASE_DIR / "chrome_profile"
LOG_PATH = BASE_DIR / "automation.log"
DAILY_EMAIL_STATE_PATH = BASE_DIR / ".daily_email_state.json"

IST_TZ = timezone(timedelta(hours=5, minutes=30))

STATUS_PENDING = "Pending"
STATUS_SENT = "Sent"
STATUS_APPLIED_PORTAL = "Applied via Portal"
STATUS_NEEDS_REVIEW = "Needs Manual Review"

VALID_STATUSES = {
    STATUS_PENDING,
    STATUS_SENT,
    STATUS_APPLIED_PORTAL,
    STATUS_NEEDS_REVIEW,
}

EMAIL_DAILY_CAP = 15
EMAIL_DELAY_MIN_SECONDS = 45
EMAIL_DELAY_MAX_SECONDS = 75
PORTAL_MAX_LINKS_PER_RUN = 10

CANDIDATE_PROFILE: dict = {
    "full_name": "Neel Pavasiya",
    "first_name": "Neel",
    "last_name": "Pavasiya",
    "email": os.getenv("GMAIL_USER", "").strip() or "neelpavasiya@gmail.com",
    "phone": os.getenv("CANDIDATE_PHONE", "").strip(),
    "linkedin_url": os.getenv("CANDIDATE_LINKEDIN", "").strip(),
    "github_url": os.getenv("CANDIDATE_GITHUB", "").strip(),
    "location": "Kandivali, Mumbai, Maharashtra, India",
    "city": "Mumbai",
    "state": "Maharashtra",
    "country": "India",
    "work_preference": "Mumbai & Remote",
    "education": "M.Sc. in Artificial Intelligence",
    "experience_years": "1",
    "market_analytics_experience": "4.5+ years independent technical & equity market data analysis",
    "target_roles": [
        "Data Analyst",
        "Business Intelligence (BI) Analyst",
        "Junior AI/ML Engineer",
        "Data Science Intern/Fresher",
    ],
    "core_skills": [
        "Python",
        "SQL",
        "Power BI (DAX)",
        "FastAPI",
        "REST APIs",
        "NLP",
        "Sentence Transformers",
        "React",
        "MySQL",
        "Financial & Equity Market Data Analysis",
    ],
    "key_projects": [
        {
            "name": "AI-Powered Semantic Resume Screening System",
            "stack": "Python, NLP, Sentence Transformers",
            "summary": (
                "Built an end-to-end semantic matching & explainable skill-gap engine "
                "using Sentence Transformers embeddings and cosine similarity."
            ),
        },
        {
            "name": "Full-Stack Enterprise BI Platform",
            "stack": "React, FastAPI, MySQL",
            "summary": (
                "Engineered RESTful analytics APIs in FastAPI backed by MySQL and an "
                "interactive React dashboard for KPI tracking and reporting."
            ),
        },
    ],
    "resume_path": str(RESUME_PATH),
}


def now_ist() -> datetime:
    """Return current timezone-aware datetime in IST (UTC+05:30)."""
    return datetime.now(IST_TZ)


def today_ist_str() -> str:
    """Return today's date in IST formatted as YYYY-MM-DD."""
    return now_ist().strftime("%Y-%m-%d")


def setup_logger(name: str = "job_automation") -> logging.Logger:
    """Configure and return a logger writing to ./automation.log and stdout."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    logger.propagate = False
    return logger
