# Cloud-Based AI Resume Screening, Skill Gap Analysis & Job Recommendation System

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit App](https://img.shields.io/badge/Streamlit-1.36+-red.svg)](https://streamlit.io/)
[![Firebase Integrated](https://img.shields.io/badge/Firebase-Admin--SDK-orange.svg)](https://firebase.google.com/)
[![NLP Model](https://img.shields.io/badge/Sentence--Transformers-all--MiniLM--L6--v2-green.svg)](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
[![License: MSc AI Academic Prototype](https://img.shields.io/badge/License-Academic--MSc--AI-purple.svg)]()

## 📌 Executive Summary

This repository contains an MSc AI dissertation project implementing a **Cloud-Based Intelligent AI Resume Screening, Skill Gap Analysis, and Career Recommendation System** with **Firebase Cloud Integration** and **Explainable AI (XAI)** capabilities.

The system combines natural language processing (NLP), Sentence-Transformers sentence embeddings (`all-MiniLM-L6-v2`), dictionary-based taxonomy skill extraction, hybrid cosine semantic & skill coverage scoring, and Firebase cloud persistence (Authentication, Firestore, and Storage) alongside a local SQLite fallback.

---

## 🚀 System Features

1. **Multi-Format Document Parsing**: Supports `.pdf`, `.docx`, and `.txt` candidate resume ingestion with section & education extraction (`PyMuPDF`, `python-docx`).
2. **Transparent Skill Extraction & Skill Gap Analysis**: Detects technical skills from a structured JSON taxonomy and computes matching vs. missing required skills per job role.
3. **Hybrid AI Matching Engine**:
   - **Semantic Score (60%)**: Cosine similarity between resume embeddings and job role descriptors via SBERT (`all-MiniLM-L6-v2`).
   - **Skill Coverage Score (40%)**: Ratio of candidate skills matching mandatory job role requirements.
4. **Cloud Persistence & Security Isolation**:
   - **Firebase Authentication**: User registration, password login, and session tokens.
   - **Cloud Firestore**: User-isolated data storage under `users/{uid}/analyses/{analysis_id}`.
   - **Firebase Storage**: Resume file upload isolated under `resumes/{uid}/{timestamp}_{filename}`.
   - **Dual Persistence Architecture**: Automatic fallback to local SQLite (`database/db.py`) if offline or unconfigured.
5. **Explainable AI (XAI) & Fairness Safeguards**:
   - Transparent score breakdowns, match explanations, and learning path recommendations.
   - Strict removal/filtering of demographic or protected personal details (age, gender, ethnicity, location) from model scoring inputs.
6. **Executive PDF Export**: One-click downloadable PDF summary reports containing candidate analysis metrics and match charts (`ReportLab`).

---

## 🛠️ Architecture & Data Flow

```text
               +----------------------------------+
               |     Candidate Resume Upload      |
               |       (PDF / DOCX / TXT)         |
               +----------------------------------+
                                |
                                v
               +----------------------------------+
               |      Document Parsing Engine     |
               |      (PyMuPDF / python-docx)     |
               +----------------------------------+
                                |
                +---------------+---------------+
                |                               |
                v                               v
    +------------------------+      +------------------------+
    | Skill Extraction Engine|      | SBERT Embedding Engine |
    |   (Taxonomy Matcher)   |      |  (all-MiniLM-L6-v2)    |
    +------------------------+      +------------------------+
                |                               |
                +---------------+---------------+
                                |
                                v
               +----------------------------------+
               |   Hybrid Recommendation Engine   |
               |   60% Semantic + 40% Coverage    |
               +----------------------------------+
                                |
                +---------------+---------------+
                |                               |
                v                               v
    +------------------------+      +------------------------+
    | Firebase Cloud Storage |      | Cloud Firestore Sync   |
    |  (resumes/{uid}/...)   |      | (users/{uid}/analyses) |
    +------------------------+      +------------------------+
                |                               |
                +---------------+---------------+
                                |
                                v
               +----------------------------------+
               |   Streamlit Cloud Interactive    |
               |   Dashboard & PDF Download       |
               +----------------------------------+
```

---

## 💻 Local Setup & Execution Instructions

### 1. Prerequisites
- Windows 10/11
- Python 3.11+
- VS Code (recommended)

### 2. Environment Setup
Open PowerShell in the project directory:

```powershell
# Create & Activate Virtual Environment
python -m venv .venv
.\.venv\Scripts\activate

# Install Project Dependencies
pip install -r requirements.txt
```

### 3. Environment Variables Configuration
Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Ensure `.env` contains your Firebase Web API Key:
```env
FIREBASE_WEB_API_KEY=AIzaSy...
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### 4. Running the Streamlit Application

```powershell
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

---

## 🧪 Running the Pytest Verification Suite

The project features a comprehensive 14-test verification suite covering authentication, parsing, AI scoring, security rules, user isolation, and cascade deletion.

To run the complete test suite:

```powershell
.\.venv\Scripts\pytest.exe -v
```

Expected Output:
```text
tests/test_auth_service.py PASSED
tests/test_deletion.py PASSED
tests/test_explainability.py PASSED
tests/test_firebase_connection.py PASSED
tests/test_firebase_service.py PASSED
tests/test_firebase_storage.py PASSED
tests/test_full_regression.py PASSED
tests/test_parser.py PASSED
tests/test_report_generator.py PASSED
tests/test_skill_extractor.py PASSED
tests/test_skill_gap.py PASSED
tests/test_user_isolation.py PASSED
================ 14 passed in 34.74s ================
```

---

## 📁 Repository Project Structure

```text
resume_ai_project/
├── .streamlit/               # Streamlit UI configuration & secrets
├── assets/                   # UI stylesheets (styles.css)
├── config/                   # System settings & Firebase Admin SDK initialization
│   ├── firebase_config.py
│   └── settings.py
├── data/                     # Job taxonomy JSON datasets & local upload storage
│   ├── job_roles.json
│   └── skills.json
├── database/                 # Dual persistence SQLite database module
│   └── db.py
├── modules/                  # Core AI NLP & Cloud Service modules
│   ├── auth_service.py
│   ├── education_extractor.py
│   ├── embedding_engine.py
│   ├── explainability_engine.py
│   ├── firebase_service.py
│   ├── firebase_storage.py
│   ├── recommendation_engine.py
│   ├── report_generator.py
│   ├── resume_parser.py
│   ├── skill_extractor.py
│   ├── skill_gap_analyzer.py
│   └── text_cleaner.py
├── tests/                    # Pytest unit & regression test suite
│   ├── test_auth_service.py
│   ├── test_deletion.py
│   ├── test_explainability.py
│   ├── test_firebase_connection.py
│   ├── test_firebase_service.py
│   ├── test_firebase_storage.py
│   ├── test_full_regression.py
│   ├── test_parser.py
│   ├── test_report_generator.py
│   ├── test_skill_extractor.py
│   ├── test_skill_gap.py
│   └── test_user_isolation.py
├── app.py                    # Main Streamlit web application interface
├── firestore.rules           # Cloud Firestore Security Rules
├── storage.rules             # Firebase Storage Security Rules
├── FIREBASE_SETUP.md         # Step-by-step cloud configuration guide
├── VIVA_NOTES.md             # MSc AI viva presentation defense guide
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 📜 Academic Disclaimer

This application is an MSc AI academic decision-support prototype. It is designed to assist human recruiters by highlighting matching candidate skill sets and providing explainable similarity metrics. It is not an automated employment decision tool and must not be used as the sole basis for hiring decisions.

---

## 🤖 Daily Mumbai Data & AI Job Automation System

An end-to-end local Python automation suite inside this workspace that discovers fresh (24–48h) Data Analyst, BI Analyst, Data Science, and Junior AI/ML opportunities in Mumbai & Remote, maintains `./Mumbai_Job_Tracker.xlsx`, sends tailored HTML cold emails with `./Neel_Pavasiya_Resume.pdf` attached, and assists with portal applications using a persistent Chrome profile.

### Automation Architecture

- `job_config.py` — Candidate profile (`Neel Pavasiya`), constants, IST timestamps, and unified logging to `./automation.log`.
- `tracker.py` — Initializes and maintains `./Mumbai_Job_Tracker.xlsx` with exact 10-column schema and deduplication (`Company Name + Job Title`, `HR Email`, and `Direct Apply Link`).
- `llm_helper.py` — Optional Gemini / OpenAI / Ollama extraction & email tailoring with deterministic regex & HTML template fallbacks (works 100% offline/keyless too).
- `scraper.py` — **Module 1**: Searches DuckDuckGo (hiring posts with `@` HR emails + job boards), LinkedIn public 48h entry-level listings, and Internshala; appends unique leads as `Pending`.
- `email_sender.py` — **Module 2**: Filters `Pending` rows with valid `@` HR emails, sends tailored HTML emails via `smtp.gmail.com:465` with `./Neel_Pavasiya_Resume.pdf`, sleeps `45–75s` between emails, caps at `15/day`, and immediately updates status to `Sent`.
- `portal_applier.py` — **Module 3**: Processes up to `10` `Apply via Portal` rows per run in Playwright (`./chrome_profile`), auto-fills fields and uploads `./Neel_Pavasiya_Resume.pdf`, and pauses for human review before submission or on CAPTCHAs/custom questions.
- `main.py` — Orchestrates `scraper.py` → `email_sender.py` → `portal_applier.py` sequentially and logs to `./automation.log`.

### 1. Install Dependencies & Playwright Browsers

Run inside PowerShell from `C:\Users\Neel\OneDrive\Documents\resume_ai_project`:

```powershell
# Activate virtual environment
.\.venv\Scripts\activate

# Install all Python dependencies
pip install -r requirements.txt

# Install Playwright Chromium browser (required for portal_applier.py)
playwright install chromium
```

### 2. Place Your Resume & Configure `.env` (`GMAIL_APP_PASSWORD`)

1. Place your PDF resume at the workspace root as **`./Neel_Pavasiya_Resume.pdf`**.
2. Create a 16-character **Google App Password**:
   - Go to [Google Account Security](https://myaccount.google.com/security) → enable **2-Step Verification**.
   - Visit **App Passwords** (`https://myaccount.google.com/apppasswords`), create a new app password (e.g., `Job Automation`), and copy the 16-character code.
3. Add the following variables to your `.env` file (see `.env.example`):

```env
GMAIL_USER=neelpavasiya@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
CANDIDATE_PHONE=+91-XXXXXXXXXX
```

*(Optional)* Add `GEMINI_API_KEY=...` or `OPENAI_API_KEY=...` in `.env` if you want LLM-enhanced extraction and email phrasing; otherwise the built-in regex parser and dynamic HTML templates are used automatically.

### 3. One-Time Portal Login Setup & Manual Run

Save your LinkedIn, Naukri, and Internshala sessions in `./chrome_profile` once:

```powershell
.\.venv\Scripts\python.exe portal_applier.py --setup-login
```

Test the pipeline safely:

```powershell
# Run full pipeline (or preview emails first with --dry-run-email)
.\.venv\Scripts\python.exe main.py --dry-run-email

# Run full live pipeline
.\.venv\Scripts\python.exe main.py
```

### 4. Schedule Daily Execution at 12:00 PM IST (Windows Task Scheduler)

Ensure your Windows system time zone is set to **(UTC+05:30) Chennai, Kolkata, Mumbai, New Delhi (IST)**, then run **one** of the following commands in an elevated/standard PowerShell or CMD prompt:

**PowerShell / CMD (`schtasks`)**:

```powershell
schtasks /Create /TN "Mumbai_Data_AI_Job_Automation" /TR "cmd /c cd /d C:\Users\Neel\OneDrive\Documents\resume_ai_project && C:\Users\Neel\OneDrive\Documents\resume_ai_project\.venv\Scripts\python.exe C:\Users\Neel\OneDrive\Documents\resume_ai_project\main.py" /SC DAILY /ST 12:00 /F
```

Verify or trigger the scheduled task anytime:

```powershell
# Check task status
schtasks /Query /TN "Mumbai_Data_AI_Job_Automation" /V /FO LIST

# Run immediately to test
schtasks /Run /TN "Mumbai_Data_AI_Job_Automation"
```

### 5. Cloud Execution via GitHub Actions (Runs at 12:00 PM IST Even When Laptop Is Off)

A pre-configured workflow is included at `.github/workflows/daily_jobs.yml` (`cron: "30 6 * * *"` = **12:00 PM IST** daily). It runs `scraper.py` + `email_sender.py` in the cloud, commits updates back to `Mumbai_Job_Tracker.xlsx`, and uploads `automation.log`.

1. Push this project to a **Private** GitHub repository (keep it private so your resume and tracker stay private), including `./Neel_Pavasiya_Resume.pdf`.
2. In your GitHub repository go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `GMAIL_USER` (`neelpavasiya@gmail.com`)
   - `GMAIL_APP_PASSWORD` (your 16-char Google App Password)
   - *(Optional)* `GEMINI_API_KEY` or `OPENAI_API_KEY`
3. Test manually anytime via **Actions → Daily Mumbai Data & AI Job Automation → Run workflow** (you can toggle `dry_run_email: true` first).
4. Whenever you open your laptop, pull the latest `Mumbai_Job_Tracker.xlsx` and run `portal_applier.py` interactively to review and submit portal-only applications:
   ```powershell
   git pull
   .\.venv\Scripts\python.exe portal_applier.py
   ```

