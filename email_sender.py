"""Module 2: AI-Tailored Cold Email Sender (email_sender.py).

Filters Mumbai_Job_Tracker.xlsx for Pending rows with valid HR emails, generates
tailored HTML emails, attaches Neel_Pavasiya_Resume.pdf, sends via Gmail SSL
(port 465) with 45-75s randomized delays and a 15 emails/day cap, and immediately
updates Mail Sent Status to 'Sent' after each successful send.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import smtplib
import time
from email.message import EmailMessage
from html import unescape
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from job_config import (
    BASE_DIR,
    CANDIDATE_PROFILE,
    DAILY_EMAIL_STATE_PATH,
    EMAIL_DAILY_CAP,
    EMAIL_DELAY_MAX_SECONDS,
    EMAIL_DELAY_MIN_SECONDS,
    RESUME_PATH,
    STATUS_PENDING,
    STATUS_SENT,
    setup_logger,
    today_ist_str,
)
from llm_helper import generate_tailored_email
from tracker import ensure_tracker_exists, is_valid_email, load_rows, update_row_status

logger = setup_logger("email_sender")


def _load_daily_sent_count() -> int:
    """Return number of cold emails already sent today (IST) from state file."""
    today = today_ist_str()
    if not DAILY_EMAIL_STATE_PATH.exists():
        return 0
    try:
        data = json.loads(DAILY_EMAIL_STATE_PATH.read_text(encoding="utf-8"))
        if data.get("date") == today:
            return int(data.get("sent_count", 0))
    except Exception:
        pass
    return 0


def _increment_daily_sent_count() -> int:
    """Persist incremented daily email count for today (IST)."""
    today = today_ist_str()
    new_count = _load_daily_sent_count() + 1
    DAILY_EMAIL_STATE_PATH.write_text(
        json.dumps({"date": today, "sent_count": new_count}, indent=2),
        encoding="utf-8",
    )
    return new_count


def _html_to_plain_text(html_body: str) -> str:
    """Convert HTML body into a clean plain-text fallback for email clients."""
    text = re.sub(r"<br\s*/?>", "\n", html_body, flags=re.IGNORECASE)
    text = re.sub(r"</p>|</li>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<li>", "- ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n{3,}", "\n\n", unescape(text)).strip()


def _build_email_message(
    sender_email: str,
    recipient_email: str,
    subject: str,
    html_body: str,
    resume_path: Path,
) -> EmailMessage:
    """Construct a MIME EmailMessage with plain-text + HTML + PDF attachment."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{CANDIDATE_PROFILE['full_name']} <{sender_email}>"
    msg["To"] = recipient_email
    msg["Reply-To"] = sender_email

    msg.set_content(_html_to_plain_text(html_body))
    msg.add_alternative(html_body, subtype="html")

    pdf_bytes = resume_path.read_bytes()
    msg.add_attachment(
        pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename=resume_path.name,
    )
    return msg


def run_email_sender(dry_run: bool = False) -> dict[str, int]:
    """Send tailored cold emails to Pending HR email leads up to the daily cap."""
    load_dotenv(BASE_DIR / ".env", override=False)
    ensure_tracker_exists()
    logger.info("Starting Module 2: AI-Tailored Cold Email Sender (dry_run=%s)...", dry_run)

    rows = load_rows()
    eligible = [
        row
        for row in rows
        if row.get("Mail Sent Status") == STATUS_PENDING and is_valid_email(row.get("HR Email"))
    ]

    if not eligible:
        logger.info("No Pending rows with valid HR Email addresses found.")
        return {"eligible": 0, "sent": 0, "failed": 0, "skipped_cap": 0}

    sent_today = _load_daily_sent_count()
    remaining_quota = max(0, EMAIL_DAILY_CAP - sent_today)
    if remaining_quota == 0:
        logger.warning("Daily cap of %d emails already reached for %s.", EMAIL_DAILY_CAP, today_ist_str())
        return {"eligible": len(eligible), "sent": 0, "failed": 0, "skipped_cap": len(eligible)}

    if not dry_run:
        if not RESUME_PATH.exists():
            logger.error(
                "Resume file not found at %s. Place Neel_Pavasiya_Resume.pdf in workspace root before sending.",
                RESUME_PATH,
            )
            return {"eligible": len(eligible), "sent": 0, "failed": 0, "skipped_cap": 0}

        gmail_user = os.getenv("GMAIL_USER", "").strip()
        gmail_pass = os.getenv("GMAIL_APP_PASSWORD", "").strip()
        if not gmail_user or not gmail_pass or "YOUR_" in gmail_pass.upper():
            logger.error("Missing GMAIL_USER or GMAIL_APP_PASSWORD in .env. Aborting email send.")
            return {"eligible": len(eligible), "sent": 0, "failed": 0, "skipped_cap": 0}
    else:
        gmail_user = os.getenv("GMAIL_USER", "").strip() or CANDIDATE_PROFILE["email"]
        gmail_pass = ""

    batch = eligible[:remaining_quota]
    skipped_cap = max(0, len(eligible) - len(batch))
    sent_count = 0
    failed_count = 0

    for idx, row in enumerate(batch):
        recipient = row["HR Email"].strip()
        company = row["Company Name"]
        job_title = row["Job Title"]

        subject, html_body = generate_tailored_email(row, CANDIDATE_PROFILE)

        if dry_run:
            logger.info("[DRY RUN] Would send to %s (%s - %s) | Subject: %s", recipient, company, job_title, subject)
            sent_count += 1
            continue

        try:
            msg = _build_email_message(gmail_user, recipient, subject, html_body, RESUME_PATH)
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
                smtp.login(gmail_user, gmail_pass)
                smtp.send_message(msg)

            update_row_status(row["_row_index"], STATUS_SENT)
            daily_total = _increment_daily_sent_count()
            sent_count += 1
            logger.info(
                "Sent email %d/%d (daily total %d/%d) to %s for %s at %s",
                sent_count,
                len(batch),
                daily_total,
                EMAIL_DAILY_CAP,
                recipient,
                job_title,
                company,
            )
        except Exception as exc:
            failed_count += 1
            logger.error("Failed sending email to %s (%s): %s", recipient, company, exc)
            continue

        if idx < len(batch) - 1:
            delay = random.uniform(EMAIL_DELAY_MIN_SECONDS, EMAIL_DELAY_MAX_SECONDS)
            logger.info("Deliverability safeguard: sleeping %.1f seconds before next email...", delay)
            time.sleep(delay)

    logger.info(
        "Email sender complete: eligible=%d, sent=%d, failed=%d, deferred_by_cap=%d",
        len(eligible),
        sent_count,
        failed_count,
        skipped_cap,
    )
    return {
        "eligible": len(eligible),
        "sent": sent_count,
        "failed": failed_count,
        "skipped_cap": skipped_cap,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send AI-tailored cold emails to HR leads.")
    parser.add_argument("--dry-run", action="store_true", help="Preview emails without sending or updating Excel.")
    args = parser.parse_args()
    result = run_email_sender(dry_run=args.dry_run)
    print(f"Email sender complete: {result}")
