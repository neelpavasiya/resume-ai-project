"""Verification tests for the Mumbai Data & AI Job Automation System."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import openpyxl

import email_sender
import job_config
import llm_helper
import main as orchestrator
import portal_applier
import scraper
import tracker


def test_tracker_init_columns_and_deduplication(tmp_path: Path):
    xlsx = tmp_path / "test_tracker.xlsx"
    tracker.ensure_tracker_exists(xlsx)
    assert xlsx.exists()

    wb = openpyxl.load_workbook(xlsx)
    ws = wb.active
    headers = [ws.cell(row=1, column=i).value for i in range(1, 11)]
    assert headers == [
        "Date Added",
        "Company Name",
        "HR Name",
        "HR Email",
        "Job Title",
        "Role Type",
        "Location",
        "Listed / Expected Salary",
        "Direct Apply Link",
        "Mail Sent Status",
    ]
    wb.close()

    jobs = [
        {
            "Company Name": "Finlytics India",
            "HR Name": "",
            "HR Email": "hr@finlytics.in",
            "Job Title": "Data Analyst",
            "Role Type": "Full-Time 0–1 Yr",
            "Location": "Mumbai",
            "Listed / Expected Salary": "",
            "Direct Apply Link": "https://finlytics.in/jobs/da-1?utm_source=linkedin",
        },
        # Duplicate by Company + Title (case-insensitive)
        {
            "Company Name": "finlytics india",
            "HR Name": "Priya",
            "HR Email": "careers@finlytics.in",
            "Job Title": "Data Analyst",
            "Location": "Mumbai",
            "Direct Apply Link": "https://other.link/123",
        },
        # Duplicate by HR Email
        {
            "Company Name": "Finlytics Group",
            "HR Email": "HR@FINLYTICS.IN",
            "Job Title": "BI Analyst",
            "Location": "Mumbai",
            "Direct Apply Link": "https://other.link/456",
        },
        # Duplicate by normalized Direct Apply Link
        {
            "Company Name": "Another Co",
            "HR Email": "Apply via Portal",
            "Job Title": "Junior ML Engineer",
            "Location": "Remote",
            "Direct Apply Link": "https://finlytics.in/jobs/da-1/",
        },
        # Unique portal job
        {
            "Company Name": "QuantAI Labs",
            "HR Email": "",
            "Job Title": "Junior AI/ML Engineer",
            "Role Type": "Full-Time 0–1 Yr",
            "Location": "Remote",
            "Direct Apply Link": "https://linkedin.com/jobs/view/999999",
        },
    ]

    result = tracker.append_jobs(jobs, path=xlsx)
    assert result == {"added": 2, "skipped_duplicates": 3}

    rows = tracker.load_rows(path=xlsx)
    assert len(rows) == 2
    assert rows[0]["HR Name"] == "HR Team"
    assert rows[0]["Listed / Expected Salary"] == "Not Disclosed"
    assert rows[0]["Mail Sent Status"] == "Pending"
    assert rows[1]["HR Email"] == "Apply via Portal"


def test_regex_extraction_and_tailored_email():
    snippet = (
        "AlphaPulse Analytics is hiring a Junior BI Analyst in Mumbai (0-1 year). "
        "CTC: ₹4.5 - 6 LPA. Send your resume to Contact Ananya Sharma at talent@alphapulse.in."
    )
    lead = llm_helper.extract_job_lead(
        raw_text=snippet,
        title_hint="Junior BI Analyst - AlphaPulse Analytics",
        source_url="https://example-jobs.in/101",
    )
    assert lead["hr_email"] == "talent@alphapulse.in"
    assert "4.5" in lead["salary"]
    assert "Mumbai" in lead["location"]

    subject, body = llm_helper.generate_tailored_email(
        {
            "Company Name": "AlphaPulse Analytics",
            "Job Title": "Junior BI Analyst",
            "HR Name": "Ananya Sharma",
            "Location": "Mumbai",
        }
    )
    assert "AlphaPulse Analytics" in subject
    assert "Junior BI Analyst" in subject
    assert "M.Sc. in Artificial Intelligence" in body
    assert "Power BI" in body
    assert "4.5+ years" in body
    assert "Neel Pavasiya" in body


def test_scraper_relevance_filter():
    assert scraper.is_relevant_posting("Data Analyst Intern", "Mumbai fresher Python SQL", "Mumbai")
    assert scraper.is_relevant_posting("Junior AI/ML Engineer", "Remote 0-1 year NLP", "Remote")
    assert not scraper.is_relevant_posting("Senior Data Analyst", "5+ years experience required", "Mumbai")
    assert not scraper.is_relevant_posting("Sales Executive", "B2B cold calling", "Mumbai")
    assert not scraper.is_relevant_posting("1557 Fresher IT/Software Job vacancies", "Data Analytics", "Mumbai")
    assert scraper._is_aggregator_category_url("https://internshala.com/jobs/analytics-jobs/")
    assert not scraper._is_aggregator_category_url("https://internshala.com/internship/detail/data-science-123")
    assert llm_helper.extract_emails_from_text("complaints@internshala.com hr@startup.in") == ["hr@startup.in"]
    assert llm_helper.extract_salary_from_text("INR rs. per month") == "Not Disclosed"


def test_email_sender_sends_and_updates_status(tmp_path: Path, monkeypatch):
    xlsx = tmp_path / "tracker.xlsx"
    resume = tmp_path / "Neel_Pavasiya_Resume.pdf"
    resume.write_bytes(b"%PDF-1.4 mock resume bytes")
    state_file = tmp_path / ".daily_email_state.json"

    tracker.append_jobs(
        [
            {
                "Company Name": "DataCorp Mumbai",
                "HR Name": "Rohan",
                "HR Email": "rohan@datacorp.in",
                "Job Title": "Data Analyst",
                "Location": "Mumbai",
            },
            {
                "Company Name": "PortalOnly Co",
                "HR Email": "Apply via Portal",
                "Job Title": "BI Analyst",
                "Location": "Mumbai",
                "Direct Apply Link": "https://naukri.com/job/123",
            },
        ],
        path=xlsx,
    )

    monkeypatch.setattr(tracker, "TRACKER_PATH", xlsx)
    monkeypatch.setattr(email_sender, "RESUME_PATH", resume)
    monkeypatch.setattr(email_sender, "DAILY_EMAIL_STATE_PATH", state_file)
    monkeypatch.setenv("GMAIL_USER", "neelpavasiya@gmail.com")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "abcd efgh ijkl mnop")
    monkeypatch.setattr(email_sender.time, "sleep", lambda _: None)

    orig_load_rows = tracker.load_rows
    orig_update_row_status = tracker.update_row_status
    monkeypatch.setattr(email_sender, "ensure_tracker_exists", lambda: tracker.ensure_tracker_exists(xlsx))
    monkeypatch.setattr(email_sender, "load_rows", lambda: orig_load_rows(xlsx))
    monkeypatch.setattr(email_sender, "update_row_status", lambda r, s: orig_update_row_status(r, s, xlsx))

    mock_smtp = MagicMock()
    with patch("email_sender.smtplib.SMTP_SSL") as smtp_cls:
        smtp_cls.return_value.__enter__.return_value = mock_smtp
        summary = email_sender.run_email_sender(dry_run=False)

    assert summary["eligible"] == 1
    assert summary["sent"] == 1
    assert mock_smtp.login.called
    assert mock_smtp.send_message.called

    rows = orig_load_rows(xlsx)
    assert rows[0]["Mail Sent Status"] == "Sent"
    assert rows[1]["Mail Sent Status"] == "Pending"


def test_portal_applier_non_interactive_respects_pending(tmp_path: Path, monkeypatch):
    xlsx = tmp_path / "tracker.xlsx"
    tracker.append_jobs(
        [
            {
                "Company Name": "PortalCo",
                "HR Email": "Apply via Portal",
                "Job Title": "Data Science Intern",
                "Location": "Remote",
                "Direct Apply Link": "https://internshala.com/internship/detail/123",
            }
        ],
        path=xlsx,
    )
    orig_load_rows = tracker.load_rows
    monkeypatch.setattr(portal_applier, "ensure_tracker_exists", lambda: tracker.ensure_tracker_exists(xlsx))
    monkeypatch.setattr(portal_applier, "load_rows", lambda: orig_load_rows(xlsx))
    monkeypatch.setattr(portal_applier.sys.stdin, "isatty", lambda: False)

    summary = portal_applier.run_portal_applier(max_links=10)
    assert summary["eligible"] == 1
    assert summary["skipped"] == 1
    assert orchestrator.main is not None
    assert job_config.EMAIL_DAILY_CAP == 15
