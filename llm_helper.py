"""Optional LLM helper (Gemini / OpenAI / Ollama) with deterministic regex & template fallbacks."""

from __future__ import annotations

import html
import json
import os
import re
from typing import Any

import requests

from job_config import CANDIDATE_PROFILE, setup_logger

logger = setup_logger("llm_helper")

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
SALARY_PATTERN = re.compile(
    r"(?:₹|INR|Rs\.?)\s*\d[\d,.]*(?:\s*(?:LPA|lpa|k|K|lakhs?|Lakhs?|/\s*month|pm|PM))?"
    r"(?:\s*[-–to]+\s*(?:₹|INR|Rs\.?)?\s*\d[\d,.]*(?:\s*(?:LPA|lpa|k|K|lakhs?|Lakhs?|/\s*month|pm|PM))?)?"
    r"|(?:\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?\s*LPA)",
    re.IGNORECASE,
)

IGNORED_EMAIL_PREFIXES = (
    "noreply",
    "no-reply",
    "donotreply",
    "complaints@",
    "grievance@",
    "support@",
    "helpdesk@",
    "privacy@",
    "legal@",
    "abuse@",
    "feedback@",
    "webmaster@",
)

IGNORED_EMAIL_DOMAINS = (
    "example.com",
    "sentry.io",
    "wixpress.com",
    "schema.org",
    "w3.org",
    "internshala.com",
    "naukri.com",
    "linkedin.com",
    "indeed.com",
    "glassdoor.com",
    "foundit.in",
    "shine.com",
    "freshersworld.com",
)


def _call_llm(prompt: str, expect_json: bool = False, timeout: int = 25) -> str | None:
    """Call Gemini, OpenAI, or local Ollama if configured; otherwise return None."""
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
            f":generateContent?key={gemini_key}"
        )
        payload: dict[str, Any] = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        if expect_json:
            payload["generationConfig"]["responseMimeType"] = "application/json"
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return text.strip()
        except Exception as exc:
            logger.warning("Gemini API call failed, falling back to local logic: %s", exc)

    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if openai_key:
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
        headers = {"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        }
        if expect_json:
            payload["response_format"] = {"type": "json_object"}
        try:
            resp = requests.post(
                f"{base_url}/chat/completions", headers=headers, json=payload, timeout=timeout
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            logger.warning("OpenAI-compatible API call failed, falling back: %s", exc)

    ollama_model = os.getenv("OLLAMA_MODEL", "").strip()
    if ollama_model:
        ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        try:
            resp = requests.post(
                f"{ollama_url}/api/generate",
                json={"model": ollama_model, "prompt": prompt, "stream": False},
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json().get("response", "").strip() or None
        except Exception as exc:
            logger.warning("Ollama call failed, falling back: %s", exc)

    return None


def extract_emails_from_text(text: str) -> list[str]:
    """Extract plausible HR/recruiter emails using regex while filtering noise."""
    if not text:
        return []
    matches = EMAIL_PATTERN.findall(text)
    cleaned: list[str] = []
    for email in matches:
        low = email.lower()
        if any(low.startswith(pref) for pref in IGNORED_EMAIL_PREFIXES):
            continue
        if any(bad in low for bad in IGNORED_EMAIL_DOMAINS):
            continue
        if low.endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")):
            continue
        if email not in cleaned:
            cleaned.append(email)
    return cleaned


def extract_salary_from_text(text: str) -> str:
    """Extract salary/stipend string from snippet or return 'Not Disclosed'."""
    if not text:
        return "Not Disclosed"
    match = SALARY_PATTERN.search(text)
    if match:
        return re.sub(r"\s+", " ", match.group(0)).strip()
    return "Not Disclosed"


def _regex_extract_job_lead(
    raw_text: str,
    title_hint: str,
    source_url: str,
    default_location: str = "Mumbai / Remote",
) -> dict[str, Any]:
    """Deterministic regex & heuristic fallback parser for job snippets/pages."""
    emails = extract_emails_from_text(raw_text)
    hr_email = emails[0] if emails else "Apply via Portal"
    salary = extract_salary_from_text(raw_text)

    combined = f"{title_hint} {raw_text}"
    low = combined.lower()

    # Role type classification
    if any(k in low for k in ("intern", "internship", "stipend", "trainee")):
        role_type = "Internship"
    elif any(k in low for k in ("fresher", "0-1", "0–1", "entry level", "junior", "graduate")):
        role_type = "Full-Time 0–1 Yr"
    else:
        role_type = "Full-Time 0–1 Yr"

    # Location detection
    if "mumbai" in low and "remote" in low:
        location = "Mumbai / Remote"
    elif "navi mumbai" in low:
        location = "Navi Mumbai, Maharashtra"
    elif "thane" in low:
        location = "Thane / Mumbai"
    elif "mumbai" in low:
        location = "Mumbai, Maharashtra"
    elif "remote" in low or "work from home" in low or "wfh" in low:
        location = "Remote (India)"
    else:
        location = default_location

    # HR Name extraction
    hr_name = "HR Team"
    hr_match = re.search(
        r"(?:contact|reach out to|send (?:your )?(?:cv|resume) to|hr[:\-]?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        raw_text,
    )
    if hr_match:
        candidate_name = hr_match.group(1).strip()
        if candidate_name.lower() not in {"hr", "team", "us", "me", "resume", "cv", "mail"}:
            hr_name = candidate_name

    # Company Name extraction
    company = "Unknown Company"
    comp_patterns = [
        re.compile(r"\bat\s+([A-Z][A-Za-z0-9&.\- ]{1,40}?)(?:\s*[-|•,(]|\s+in\s+|\s+is\s+hiring|$)"),
        re.compile(r"^([A-Z][A-Za-z0-9&.\- ]{1,35}?)\s+is\s+(?:hiring|looking\s+for)"),
        re.compile(r"[-|•]\s*([A-Z][A-Za-z0-9&.\- ]{2,35})$"),
    ]
    for pat in comp_patterns:
        m = pat.search(title_hint) or pat.search(raw_text[:250])
        if m:
            cand = m.group(1).strip(" -|•,.")
            if cand and len(cand) >= 2 and cand.lower() not in {"linkedin", "naukri", "internshala", "indeed"}:
                company = cand
                break

    if company == "Unknown Company" and hr_email != "Apply via Portal":
        domain_part = hr_email.split("@")[1].split(".")[0]
        if domain_part.lower() not in {"gmail", "yahoo", "outlook", "hotmail", "protonmail", "rediffmail"}:
            company = domain_part.capitalize()

    # Job Title extraction
    job_title = title_hint.split(" - ")[0].split(" | ")[0].strip()
    if not job_title or len(job_title) > 75:
        role_match = re.search(
            r"((?:Junior|Jr\.?|Associate|Trainee|Entry[- ]Level)?\s*"
            r"(?:Data\s+Analyst|Business\s+Intelligence(?:\s+Analyst)?|BI\s+Analyst|"
            r"Data\s+Science(?:\s+Intern)?|Data\s+Scientist|AI/ML\s+Engineer|"
            r"Machine\s+Learning\s+(?:Engineer|Intern)|AI\s+Engineer|Analytics\s+Intern))",
            combined,
            re.IGNORECASE,
        )
        job_title = role_match.group(1).strip() if role_match else "Data / AI Analyst"

    return {
        "company_name": company[:80],
        "hr_name": hr_name[:60],
        "hr_email": hr_email,
        "job_title": job_title[:80],
        "role_type": role_type,
        "location": location,
        "salary": salary,
        "direct_apply_link": source_url,
    }


def extract_job_lead(
    raw_text: str,
    title_hint: str,
    source_url: str,
    default_location: str = "Mumbai / Remote",
) -> dict[str, Any]:
    """Parse a raw job posting using regex + optional LLM refinement."""
    regex_data = _regex_extract_job_lead(raw_text, title_hint, source_url, default_location)

    prompt = (
        "Extract structured job posting fields from the text below for an entry-level "
        "Data Analyst / BI Analyst / Junior AI-ML Engineer / Data Science Intern job in India.\n"
        "Return ONLY valid JSON with keys: "
        '{"company_name": str, "hr_name": str, "hr_email": str, "job_title": str, '
        '"role_type": str, "location": str, "salary": str, "is_relevant": bool}.\n'
        "Rules: default hr_name='HR Team', hr_email='Apply via Portal' if none, "
        "salary='Not Disclosed' if missing. Set is_relevant=false if senior (3+ yrs exp) or unrelated.\n\n"
        f"Title Hint: {title_hint}\nSource URL: {source_url}\nText:\n{raw_text[:2500]}"
    )

    llm_raw = _call_llm(prompt, expect_json=True)
    if not llm_raw:
        return {**regex_data, "is_relevant": True}

    try:
        cleaned = re.sub(r"^```json\s*|\s*```$", "", llm_raw.strip(), flags=re.MULTILINE)
        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            return {**regex_data, "is_relevant": True}

        # Prefer regex-verified email if LLM missed it
        llm_email = str(parsed.get("hr_email", "")).strip()
        final_email = (
            llm_email
            if EMAIL_PATTERN.match(llm_email)
            else regex_data["hr_email"]
        )

        return {
            "company_name": str(parsed.get("company_name") or regex_data["company_name"]).strip(),
            "hr_name": str(parsed.get("hr_name") or regex_data["hr_name"]).strip() or "HR Team",
            "hr_email": final_email,
            "job_title": str(parsed.get("job_title") or regex_data["job_title"]).strip(),
            "role_type": str(parsed.get("role_type") or regex_data["role_type"]).strip(),
            "location": str(parsed.get("location") or regex_data["location"]).strip(),
            "salary": str(parsed.get("salary") or regex_data["salary"]).strip() or "Not Disclosed",
            "direct_apply_link": source_url,
            "is_relevant": bool(parsed.get("is_relevant", True)),
        }
    except Exception as exc:
        logger.debug("LLM JSON parse failed (%s); keeping regex extraction.", exc)
        return {**regex_data, "is_relevant": True}


def _template_cold_email(job: dict[str, Any], candidate: dict[str, Any] = CANDIDATE_PROFILE) -> tuple[str, str]:
    """Generate a tailored, high-converting HTML cold email without requiring external APIs."""
    company = html.escape(job.get("Company Name") or "your team")
    job_title = html.escape(job.get("Job Title") or "Data & AI Role")
    hr_name_raw = (job.get("HR Name") or "HR Team").strip()
    greeting_name = "Hiring Team" if hr_name_raw.lower() in {"hr team", "hr", "team"} else html.escape(hr_name_raw)
    location = html.escape(job.get("Location") or "Mumbai / Remote")

    title_lower = (job.get("Job Title") or "").lower()
    if any(k in title_lower for k in ("bi", "business intelligence", "power bi", "dashboard")):
        focus_line = (
            "With strong hands-on expertise in <strong>Power BI (DAX), SQL, MySQL, FastAPI, and React</strong>, "
            "I recently engineered a <strong>Full-Stack Enterprise BI Platform</strong> converting raw operational "
            "datasets into automated executive dashboards."
        )
    elif any(k in title_lower for k in ("ai", "ml", "machine learning", "nlp", "data science", "scientist")):
        focus_line = (
            "During my <strong>M.Sc. in Artificial Intelligence</strong>, I built an "
            "<strong>AI-Powered Semantic Resume Screening System</strong> using <strong>Python, NLP, and "
            "Sentence Transformers</strong>, alongside production REST APIs in <strong>FastAPI</strong>."
        )
    else:
        focus_line = (
            "I combine an <strong>M.Sc. in Artificial Intelligence</strong> with strong command over "
            "<strong>SQL, Python, Power BI (DAX), and MySQL</strong>—backed by building a "
            "<strong>Full-Stack Enterprise BI Platform</strong> and an <strong>AI-Powered Semantic Screening System</strong>."
        )

    subject = f"Application for {job.get('Job Title', 'Data / AI Role')} at {job.get('Company Name', 'Your Team')} — Neel Pavasiya (M.Sc. AI)"

    html_body = f"""<!DOCTYPE html>
<html>
<body style="font-family: 'Segoe UI', Arial, sans-serif; color: #1f2937; line-height: 1.6; font-size: 14px; max-width: 640px;">
  <p>Hi {greeting_name},</p>

  <p>I came across the <strong>{job_title}</strong> opportunity at <strong>{company}</strong> ({location}) and would love to be considered for the role.</p>

  <p>{focus_line}</p>

  <p>Additionally, I bring <strong>4.5+ years of independent technical and financial/equity market data analysis</strong> experience—translating noisy quantitative time-series data into structured, decision-ready insights.</p>

  <ul style="padding-left: 18px; margin: 10px 0;">
    <li><strong>Education:</strong> M.Sc. in Artificial Intelligence (Mumbai)</li>
    <li><strong>Core Stack:</strong> Python, SQL, Power BI (DAX), FastAPI, MySQL, NLP, Sentence Transformers, React</li>
    <li><strong>Availability:</strong> Immediate joiner for Mumbai (On-site/Hybrid) or Remote roles</li>
  </ul>

  <p>I have attached my resume (<em>Neel_Pavasiya_Resume.pdf</em>) for your review. Would welcome a brief 10-minute conversation to discuss how I can contribute to {company}'s data and analytics goals.</p>

  <p style="margin-top: 16px;">
    Best regards,<br>
    <strong>{html.escape(candidate['full_name'])}</strong><br>
    M.Sc. Artificial Intelligence | Mumbai<br>
    <a href="mailto:{html.escape(candidate['email'])}">{html.escape(candidate['email'])}</a>
  </p>
</body>
</html>"""

    return subject, html_body


def generate_tailored_email(job: dict[str, Any], candidate: dict[str, Any] = CANDIDATE_PROFILE) -> tuple[str, str]:
    """Generate (subject, html_body) using LLM if configured, else deterministic template."""
    fallback_subject, fallback_html = _template_cold_email(job, candidate)

    prompt = (
        "Write a concise, high-converting cold application email in JSON with keys "
        '{"subject": str, "html_body": str}.\n'
        "Candidate Profile:\n"
        f"- Name: {candidate['full_name']}\n"
        f"- Education: {candidate['education']}\n"
        f"- Location: {candidate['location']} (Open to Mumbai & Remote)\n"
        f"- Experience: {candidate['market_analytics_experience']}\n"
        f"- Core Skills: {', '.join(candidate['core_skills'])}\n"
        "- Key Projects: AI-Powered Semantic Resume Screening System (Python, NLP, Sentence Transformers) "
        "and Full-Stack Enterprise BI Platform (React, FastAPI, MySQL)\n\n"
        "Target Job:\n"
        f"- Company: {job.get('Company Name')}\n"
        f"- Job Title: {job.get('Job Title')}\n"
        f"- HR Name: {job.get('HR Name')}\n"
        f"- Location: {job.get('Location')}\n\n"
        "Constraints: Keep email under 165 words, clean inline-styled HTML (<p>, <ul>, <strong>), "
        "mention attached resume Neel_Pavasiya_Resume.pdf, confident yet polite tone, no placeholders."
    )

    llm_raw = _call_llm(prompt, expect_json=True)
    if not llm_raw:
        return fallback_subject, fallback_html

    try:
        cleaned = re.sub(r"^```json\s*|\s*```$", "", llm_raw.strip(), flags=re.MULTILINE)
        parsed = json.loads(cleaned)
        subject = str(parsed.get("subject", "")).strip()
        body = str(parsed.get("html_body", "")).strip()
        if subject and body and "<p" in body.lower() and candidate["full_name"].lower() in body.lower():
            return subject, body
    except Exception as exc:
        logger.debug("LLM email generation parse fallback: %s", exc)

    return fallback_subject, fallback_html
