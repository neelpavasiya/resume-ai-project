"""Master Excel tracker (Mumbai_Job_Tracker.xlsx) initialization, deduplication, and updates."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from job_config import (
    STATUS_APPLIED_PORTAL,
    STATUS_NEEDS_REVIEW,
    STATUS_PENDING,
    STATUS_SENT,
    TRACKER_PATH,
    VALID_STATUSES,
    setup_logger,
    today_ist_str,
)

logger = setup_logger("tracker")

TRACKER_COLUMNS = [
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

COLUMN_WIDTHS = {
    "Date Added": 14,
    "Company Name": 24,
    "HR Name": 20,
    "HR Email": 28,
    "Job Title": 30,
    "Role Type": 18,
    "Location": 20,
    "Listed / Expected Salary": 22,
    "Direct Apply Link": 40,
    "Mail Sent Status": 20,
}

HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="111827")
LINK_FONT = Font(name="Calibri", size=10, color="1D4ED8", underline="single")
THIN_BORDER = Border(
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
    top=Side(style="thin", color="D1D5DB"),
    bottom=Side(style="thin", color="D1D5DB"),
)

STATUS_FILLS = {
    STATUS_PENDING: PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
    STATUS_SENT: PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid"),
    STATUS_APPLIED_PORTAL: PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid"),
    STATUS_NEEDS_REVIEW: PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
}

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
TRACKING_QUERY_PREFIXES = ("utm_", "trk", "ref", "fbclid", "gclid", "source")


def is_valid_email(value: Any) -> bool:
    """Return True if value is a valid email address (and not 'Apply via Portal')."""
    if not value:
        return False
    text = str(value).strip()
    if text.lower() in {"apply via portal", "n/a", "none", "not disclosed", "-"}:
        return False
    return bool(EMAIL_REGEX.match(text))


def is_valid_url(value: Any) -> bool:
    """Return True if value is an http/https URL."""
    if not value:
        return False
    parsed = urlparse(str(value).strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _norm_text(value: Any) -> str:
    """Normalize text for case-insensitive deduplication."""
    if value is None:
        return ""
    cleaned = re.sub(r"\s+", " ", str(value).strip().lower())
    return re.sub(r"^[\W_]+|[\W_]+$", "", cleaned)


def normalize_url(url: Any) -> str:
    """Normalize URLs by stripping tracking parameters and trailing slashes."""
    if not is_valid_url(url):
        return ""
    parsed = urlparse(str(url).strip())
    kept_params = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith(TRACKING_QUERY_PREFIXES)
    ]
    clean_path = parsed.path.rstrip("/")
    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            clean_path,
            "",
            urlencode(sorted(kept_params)),
            "",
        )
    )


def ensure_tracker_exists(path: Path = TRACKER_PATH) -> Path:
    """Create Mumbai_Job_Tracker.xlsx with formatted headers if missing."""
    if path.exists():
        return path

    wb = Workbook()
    ws = wb.active
    ws.title = "Mumbai Job Tracker"

    for col_idx, header in enumerate(TRACKER_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = COLUMN_WIDTHS.get(header, 20)

    ws.row_dimensions[1].height = 26
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(TRACKER_COLUMNS))}1"

    wb.save(path)
    logger.info("Initialized new master tracker at %s", path)
    return path


def _get_header_map(ws) -> dict[str, int]:
    """Return mapping of header title -> 1-based column index."""
    header_map: dict[str, int] = {}
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=1, column=col_idx).value
        if val is not None:
            header_map[str(val).strip()] = col_idx
    for expected in TRACKER_COLUMNS:
        if expected not in header_map:
            next_col = len(header_map) + 1
            cell = ws.cell(row=1, column=next_col, value=expected)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            header_map[expected] = next_col
    return header_map


def load_rows(path: Path = TRACKER_PATH) -> list[dict[str, Any]]:
    """Read all job rows from Mumbai_Job_Tracker.xlsx with 1-based _row_index."""
    ensure_tracker_exists(path)
    wb = load_workbook(path)
    ws = wb.active
    header_map = _get_header_map(ws)

    rows: list[dict[str, Any]] = []
    for row_idx in range(2, ws.max_row + 1):
        row_data: dict[str, Any] = {"_row_index": row_idx}
        has_content = False
        for col_name in TRACKER_COLUMNS:
            col_idx = header_map[col_name]
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None and str(val).strip() != "":
                has_content = True
            row_data[col_name] = "" if val is None else str(val).strip()
        if has_content:
            rows.append(row_data)
    wb.close()
    return rows


def _sanitize_job_record(raw_job: dict[str, Any]) -> dict[str, str]:
    """Normalize a candidate job dict into exact Mumbai_Job_Tracker.xlsx columns."""
    company = str(raw_job.get("Company Name") or raw_job.get("company_name") or "").strip() or "Unknown Company"
    hr_name = str(raw_job.get("HR Name") or raw_job.get("hr_name") or "").strip() or "HR Team"

    raw_email = str(raw_job.get("HR Email") or raw_job.get("hr_email") or "").strip()
    hr_email = raw_email if is_valid_email(raw_email) else "Apply via Portal"

    job_title = str(raw_job.get("Job Title") or raw_job.get("job_title") or "").strip() or "Data / AI Analyst"
    role_type = str(raw_job.get("Role Type") or raw_job.get("role_type") or "").strip() or "Full-Time 0–1 Yr"
    location = str(raw_job.get("Location") or raw_job.get("location") or "").strip() or "Mumbai / Remote"
    salary = (
        str(raw_job.get("Listed / Expected Salary") or raw_job.get("salary") or "").strip()
        or "Not Disclosed"
    )
    apply_link = str(raw_job.get("Direct Apply Link") or raw_job.get("direct_apply_link") or "").strip()
    status = str(raw_job.get("Mail Sent Status") or raw_job.get("status") or STATUS_PENDING).strip()
    if status not in VALID_STATUSES:
        status = STATUS_PENDING

    date_added = str(raw_job.get("Date Added") or raw_job.get("date_added") or today_ist_str()).strip()

    return {
        "Date Added": date_added,
        "Company Name": company,
        "HR Name": hr_name,
        "HR Email": hr_email,
        "Job Title": job_title,
        "Role Type": role_type,
        "Location": location,
        "Listed / Expected Salary": salary,
        "Direct Apply Link": apply_link,
        "Mail Sent Status": status,
    }


def append_jobs(jobs: list[dict[str, Any]], path: Path = TRACKER_PATH) -> dict[str, int]:
    """Deduplicate and append new jobs to Mumbai_Job_Tracker.xlsx.

    Deduplication checks:
      1. Normalized (Company Name, Job Title)
      2. Normalized HR Email (when valid @ email)
      3. Normalized Direct Apply Link (when valid URL)
    """
    ensure_tracker_exists(path)
    wb = load_workbook(path)
    ws = wb.active
    header_map = _get_header_map(ws)

    existing_company_titles: set[tuple[str, str]] = set()
    existing_emails: set[str] = set()
    existing_links: set[str] = set()

    for row_idx in range(2, ws.max_row + 1):
        comp = _norm_text(ws.cell(row=row_idx, column=header_map["Company Name"]).value)
        title = _norm_text(ws.cell(row=row_idx, column=header_map["Job Title"]).value)
        email_raw = ws.cell(row=row_idx, column=header_map["HR Email"]).value
        link_raw = ws.cell(row=row_idx, column=header_map["Direct Apply Link"]).value

        if comp or title:
            existing_company_titles.add((comp, title))
        if is_valid_email(email_raw):
            existing_emails.add(str(email_raw).strip().lower())
        norm_link = normalize_url(link_raw)
        if norm_link:
            existing_links.add(norm_link)

    added = 0
    skipped = 0
    next_row = ws.max_row + 1
    # Guard against blank trailing rows if spreadsheet was manually edited
    while next_row > 2 and all(
        ws.cell(row=next_row - 1, column=header_map[c]).value in (None, "")
        for c in TRACKER_COLUMNS
    ):
        next_row -= 1

    for raw_job in jobs:
        record = _sanitize_job_record(raw_job)
        comp_title_key = (_norm_text(record["Company Name"]), _norm_text(record["Job Title"]))
        email_key = record["HR Email"].lower() if is_valid_email(record["HR Email"]) else ""
        link_key = normalize_url(record["Direct Apply Link"])

        is_dup = (
            comp_title_key in existing_company_titles
            or (email_key and email_key in existing_emails)
            or (link_key and link_key in existing_links)
        )
        if is_dup:
            skipped += 1
            continue

        for col_name in TRACKER_COLUMNS:
            col_idx = header_map[col_name]
            val = record[col_name]
            cell = ws.cell(row=next_row, column=col_idx, value=val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=(col_name in {"Job Title", "Location"}))

            if col_name == "Direct Apply Link" and is_valid_url(val):
                cell.hyperlink = val
                cell.font = LINK_FONT
            elif col_name == "Mail Sent Status":
                cell.alignment = Alignment(horizontal="center", vertical="center")
                if val in STATUS_FILLS:
                    cell.fill = STATUS_FILLS[val]

        ws.row_dimensions[next_row].height = 22
        existing_company_titles.add(comp_title_key)
        if email_key:
            existing_emails.add(email_key)
        if link_key:
            existing_links.add(link_key)

        next_row += 1
        added += 1

    ws.auto_filter.ref = f"A1:{get_column_letter(len(TRACKER_COLUMNS))}{max(1, next_row - 1)}"
    wb.save(path)
    wb.close()
    logger.info("Tracker update complete: added=%d, skipped_duplicates=%d", added, skipped)
    return {"added": added, "skipped_duplicates": skipped}


def update_row_status(row_index: int, new_status: str, path: Path = TRACKER_PATH) -> None:
    """Immediately update Mail Sent Status for a specific 1-based Excel row."""
    if new_status not in VALID_STATUSES:
        raise ValueError(f"Unsupported status '{new_status}'. Expected one of {VALID_STATUSES}.")

    ensure_tracker_exists(path)
    wb = load_workbook(path)
    ws = wb.active
    header_map = _get_header_map(ws)
    status_col = header_map["Mail Sent Status"]

    cell = ws.cell(row=row_index, column=status_col, value=new_status)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = THIN_BORDER
    if new_status in STATUS_FILLS:
        cell.fill = STATUS_FILLS[new_status]

    wb.save(path)
    wb.close()
    logger.info("Updated row %d status -> %s", row_index, new_status)
