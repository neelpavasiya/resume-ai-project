"""Module 1: Daily Job & HR Lead Discovery (scraper.py).

Searches fresh (24-48h) Data Analyst, BI Analyst, Data Science, and Junior AI/ML
roles (0-1 yr / Fresher) in Mumbai & Remote, parses fields via regex + optional LLM,
and appends unique leads to Mumbai_Job_Tracker.xlsx with status 'Pending'.
"""

from __future__ import annotations

import re
import time
from typing import Any
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup
from ddgs import DDGS

from job_config import STATUS_PENDING, setup_logger, today_ist_str
from llm_helper import extract_emails_from_text, extract_job_lead, extract_salary_from_text
from tracker import append_jobs, ensure_tracker_exists

logger = setup_logger("scraper")

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

TARGET_KEYWORDS = (
    "data analyst",
    "business intelligence",
    "bi analyst",
    "power bi",
    "data science",
    "data scientist",
    "ai/ml",
    "ai engineer",
    "ml engineer",
    "machine learning",
    "nlp",
    "analytics",
)

SENIOR_EXCLUSIONS = (
    "senior",
    "sr.",
    "sr ",
    "lead ",
    "principal",
    "staff ",
    "architect",
    "manager",
    "director",
    "vp ",
    "head of",
    "3+ years",
    "4+ years",
    "5+ years",
    "6+ years",
    "7+ years",
    "8+ years",
    "10+ years",
)

AGGREGATOR_TITLE_PATTERN = re.compile(
    r"(?:\b\d{2,}\s+(?:fresher|data|analytics|it|software|cyber|jobs|vacancies|internships)\b"
    r"|jobs?\s+in\s+(?:kolkata|pune|bengaluru|bangalore|hyderabad|chennai|delhi|noida|gurgaon))",
    re.IGNORECASE,
)

SEARCH_QUERIES = [
    'site:linkedin.com/posts ("Data Analyst" OR "BI Analyst" OR "Power BI") "Mumbai" ("@" OR "gmail.com" OR "hr@")',
    'site:linkedin.com/posts ("Data Science" OR "AI/ML" OR "Machine Learning") ("Mumbai" OR "Remote") ("fresher" OR "intern" OR "0-1") "@"',
    '("Data Analyst" OR "BI Analyst") "Mumbai" ("fresher" OR "0-1" OR "junior") ("hr@" OR "careers@" OR "send resume")',
    '("Junior AI" OR "ML Engineer" OR "Data Science Intern") ("Mumbai" OR "Remote") ("hr@" OR "careers@" OR "gmail.com")',
    'site:internshala.com/internship/detail ("data science" OR "data analytics" OR "machine learning") (mumbai OR "work from home")',
]


def is_relevant_posting(title: str, snippet: str, location: str = "") -> bool:
    """Filter for entry-level/fresher Data & AI roles in Mumbai or Remote."""
    if AGGREGATOR_TITLE_PATTERN.search(title):
        return False
    combined = f"{title} {snippet} {location}".lower()
    if any(bad in combined for bad in SENIOR_EXCLUSIONS):
        return False
    if not any(kw in combined for kw in TARGET_KEYWORDS):
        return False
    if location:
        loc_low = location.lower()
        allowed_locs = ("mumbai", "navi mumbai", "thane", "remote", "work from home", "wfh", "india", "hybrid")
        if not any(loc in loc_low for loc in allowed_locs):
            return False
    return True


def _is_aggregator_category_url(url: str) -> bool:
    """Return True if URL is a generic job-board search/category page rather than a single job."""
    low = url.lower()
    if "internshala.com/internships/" in low or "internshala.com/jobs/" in low:
        return "/detail/" not in low
    if "naukri.com/" in low and "job-listings-" not in low:
        return True
    if "freshersworld.com/" in low or "glassdoor." in low:
        return True
    return False


def _fetch_page_text(url: str, timeout: int = 7) -> str:
    """Best-effort fetch of public job page text to recover HR email or salary."""
    # Skip known login-walled or generic aggregator pages during passive HTTP enrichment
    skip_hosts = ("linkedin.com/jobs", "naukri.com", "glassdoor.", "internshala.com/internships/")
    if any(host in url.lower() for host in skip_hosts):
        return ""
    try:
        resp = requests.get(url, headers=HTTP_HEADERS, timeout=timeout)
        if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", ""):
            return ""
        soup = BeautifulSoup(resp.text, "lxml")
        for tag in soup(["script", "style", "noscript", "footer"]):
            tag.decompose()
        return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))[:4000]
    except Exception:
        return ""


def discover_via_duckduckgo(max_results_per_query: int = 8) -> list[dict[str, Any]]:
    """Search DuckDuckGo for fresh (24-48h) hiring posts with HR emails & job board listings."""
    discovered: list[dict[str, Any]] = []
    ddgs = DDGS()

    for query in SEARCH_QUERIES:
        logger.info("Running DuckDuckGo query: %s", query)
        results: list[dict[str, Any]] = []
        for tl in ("d", "w"):
            try:
                results = ddgs.text(query, region="in-en", timelimit=tl, max_results=max_results_per_query)
                if results:
                    break
            except Exception as exc:
                logger.warning("DuckDuckGo search error (timelimit=%s): %s", tl, exc)
                time.sleep(1.5)

        for item in results:
            title = str(item.get("title") or "").strip()
            href = str(item.get("href") or "").strip()
            body = str(item.get("body") or "").strip()
            if not href or _is_aggregator_category_url(href) or not is_relevant_posting(title, body):
                continue

            enriched_text = body
            if not extract_emails_from_text(body):
                page_text = _fetch_page_text(href)
                if page_text:
                    enriched_text = f"{body}\n{page_text}"

            lead = extract_job_lead(
                raw_text=enriched_text,
                title_hint=title,
                source_url=href,
                default_location="Mumbai / Remote",
            )
            if not lead.get("is_relevant", True):
                continue

            discovered.append(
                {
                    "Date Added": today_ist_str(),
                    "Company Name": lead["company_name"],
                    "HR Name": lead["hr_name"],
                    "HR Email": lead["hr_email"],
                    "Job Title": lead["job_title"],
                    "Role Type": lead["role_type"],
                    "Location": lead["location"],
                    "Listed / Expected Salary": lead["salary"],
                    "Direct Apply Link": lead["direct_apply_link"],
                    "Mail Sent Status": STATUS_PENDING,
                }
            )
        time.sleep(1.2)

    logger.info("DuckDuckGo discovery yielded %d candidate leads", len(discovered))
    return discovered


def discover_via_linkedin_guest(limit_per_role: int = 6) -> list[dict[str, Any]]:
    """Query LinkedIn's public guest jobs endpoint for last-48h entry-level Mumbai & Remote roles."""
    searches = [
        ("Data Analyst", "Mumbai, Maharashtra, India", ""),
        ("Business Intelligence Analyst", "Mumbai, Maharashtra, India", ""),
        ("Junior AI ML Engineer", "Mumbai, Maharashtra, India", ""),
        ("Data Science Intern", "India", "&f_WT=2"),
    ]
    discovered: list[dict[str, Any]] = []

    for keyword, location, extra in searches:
        url = (
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
            f"?keywords={quote_plus(keyword)}&location={quote_plus(location)}"
            f"&f_TPR=r172800&f_E=1%2C2{extra}&start=0"
        )
        try:
            resp = requests.get(url, headers=HTTP_HEADERS, timeout=12)
            if resp.status_code != 200:
                logger.warning("LinkedIn guest search (%s) returned HTTP %d", keyword, resp.status_code)
                continue
            soup = BeautifulSoup(resp.text, "lxml")
            cards = soup.select("li")[:limit_per_role]
            for card in cards:
                title_el = card.select_one("h3.base-search-card__title")
                comp_el = card.select_one("h4.base-search-card__subtitle")
                loc_el = card.select_one("span.job-search-card__location")
                link_el = card.select_one("a.base-card__full-link")
                if not title_el or not link_el:
                    continue

                job_title = title_el.get_text(strip=True)
                company = comp_el.get_text(strip=True) if comp_el else "Unknown Company"
                loc_text = loc_el.get_text(strip=True) if loc_el else location
                apply_link = link_el.get("href", "").split("?")[0].strip()

                if not is_relevant_posting(job_title, "", loc_text):
                    continue

                role_type = "Internship" if "intern" in job_title.lower() else "Full-Time 0–1 Yr"
                discovered.append(
                    {
                        "Date Added": today_ist_str(),
                        "Company Name": company,
                        "HR Name": "HR Team",
                        "HR Email": "Apply via Portal",
                        "Job Title": job_title,
                        "Role Type": role_type,
                        "Location": loc_text,
                        "Listed / Expected Salary": "Not Disclosed",
                        "Direct Apply Link": apply_link,
                        "Mail Sent Status": STATUS_PENDING,
                    }
                )
        except Exception as exc:
            logger.warning("LinkedIn guest scrape failed for '%s': %s", keyword, exc)
        time.sleep(1.5)

    logger.info("LinkedIn guest discovery yielded %d candidate leads", len(discovered))
    return discovered


def discover_via_internshala(limit_per_page: int = 8) -> list[dict[str, Any]]:
    """Scrape public Internshala listings for fresh Data & AI internships/fresher jobs."""
    urls = [
        ("https://internshala.com/internships/data-science,data-analytics,machine-learning-internship-in-mumbai/", "Internship"),
        ("https://internshala.com/internships/work-from-home-data-science,data-analytics-internships/", "Internship"),
        ("https://internshala.com/jobs/data-analytics-jobs-in-mumbai/freshers/", "Full-Time 0–1 Yr"),
    ]
    discovered: list[dict[str, Any]] = []

    for page_url, default_role_type in urls:
        try:
            resp = requests.get(page_url, headers=HTTP_HEADERS, timeout=12)
            if resp.status_code != 200:
                logger.warning("Internshala (%s) returned HTTP %d", page_url, resp.status_code)
                continue
            soup = BeautifulSoup(resp.text, "lxml")
            cards = soup.select("div.individual_internship")[:limit_per_page]
            for card in cards:
                title_el = card.select_one("h3.job-internship-name a, a.job-title-href")
                comp_el = card.select_one("p.company-name, div.company_name")
                loc_el = card.select_one("div.row-1-item.locations span, a.location_link")
                sal_el = card.select_one("span.stipend, div.other_detail_item.salary_container span")
                if not title_el:
                    continue

                job_title = title_el.get_text(strip=True)
                href = title_el.get("href", "").strip()
                apply_link = href if href.startswith("http") else f"https://internshala.com{href}"
                raw_company = comp_el.get_text(" ", strip=True) if comp_el else "Unknown Company"
                company = re.sub(
                    r"\b(?:Actively hiring|Be an early applicant)\b", "", raw_company, flags=re.IGNORECASE
                ).strip() or "Unknown Company"
                loc_text = loc_el.get_text(strip=True) if loc_el else "Mumbai / Remote"
                salary = extract_salary_from_text(sal_el.get_text(" ", strip=True) if sal_el else "")

                if not is_relevant_posting(job_title, "", loc_text):
                    continue

                discovered.append(
                    {
                        "Date Added": today_ist_str(),
                        "Company Name": company,
                        "HR Name": "HR Team",
                        "HR Email": "Apply via Portal",
                        "Job Title": job_title,
                        "Role Type": default_role_type,
                        "Location": loc_text,
                        "Listed / Expected Salary": salary,
                        "Direct Apply Link": apply_link,
                        "Mail Sent Status": STATUS_PENDING,
                    }
                )
        except Exception as exc:
            logger.warning("Internshala scrape failed for %s: %s", page_url, exc)
        time.sleep(1.0)

    logger.info("Internshala discovery yielded %d candidate leads", len(discovered))
    return discovered


def run_scraper() -> dict[str, int]:
    """Run all discovery sources and append unique jobs to Mumbai_Job_Tracker.xlsx."""
    ensure_tracker_exists()
    logger.info("Starting Module 1: Daily Job & HR Lead Discovery...")

    all_leads: list[dict[str, Any]] = []
    all_leads.extend(discover_via_duckduckgo())
    all_leads.extend(discover_via_linkedin_guest())
    all_leads.extend(discover_via_internshala())

    stats = append_jobs(all_leads)
    logger.info(
        "Discovery finished: total_raw=%d, added=%d, skipped_duplicates=%d",
        len(all_leads),
        stats["added"],
        stats["skipped_duplicates"],
    )
    return {"raw_found": len(all_leads), **stats}


if __name__ == "__main__":
    summary = run_scraper()
    print(f"Scraper complete: {summary}")
