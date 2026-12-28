"""Module 3: Portal Application Assistant (portal_applier.py).

Filters Mumbai_Job_Tracker.xlsx for Pending rows marked 'Apply via Portal' with
a valid Direct Apply Link, launches Playwright using a persistent Chrome profile
(./chrome_profile), auto-fills standard fields and uploads Neel_Pavasiya_Resume.pdf,
and pauses for human review before final submission or on CAPTCHA/custom questions.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

from job_config import (
    CANDIDATE_PROFILE,
    CHROME_PROFILE_DIR,
    PORTAL_MAX_LINKS_PER_RUN,
    RESUME_PATH,
    STATUS_APPLIED_PORTAL,
    STATUS_NEEDS_REVIEW,
    STATUS_PENDING,
    setup_logger,
)
from tracker import ensure_tracker_exists, is_valid_url, load_rows, update_row_status

logger = setup_logger("portal_applier")

APPLY_BUTTON_SELECTORS = [
    "button:has-text('Easy Apply')",
    "button:has-text('Apply Now')",
    "a:has-text('Apply Now')",
    "button:has-text('Apply on company site')",
    "button#apply-button",
    "button.jobs-apply-button",
    "button:has-text('Apply')",
]

CAPTCHA_INDICATORS = [
    "iframe[src*='recaptcha']",
    "iframe[src*='hcaptcha']",
    "iframe[src*='turnstile']",
    "text=/verify you are human/i",
    "text=/i am not a robot/i",
    "[class*='captcha' i]",
    "#captcha",
]


def _fill_first_matching(page: Page, selectors: list[str], value: str) -> bool:
    """Fill the first visible input matching any selector when empty."""
    if not value:
        return False
    for selector in selectors:
        try:
            locator = page.locator(selector).first
            if locator.count() > 0 and locator.is_visible():
                current = ""
                try:
                    current = locator.input_value().strip()
                except Exception:
                    pass
                if not current:
                    locator.fill(value)
                    return True
        except Exception:
            continue
    return False


def _detect_captcha_or_screening(page: Page) -> list[str]:
    """Detect CAPTCHAs, login prompts, or custom screening textareas/selects."""
    alerts: list[str] = []
    for sel in CAPTCHA_INDICATORS:
        try:
            if page.locator(sel).count() > 0:
                alerts.append(f"CAPTCHA/human-check detected ({sel})")
                break
        except Exception:
            continue

    url_low = page.url.lower()
    if any(k in url_low for k in ("login", "signin", "authwall", "uas/login")):
        alerts.append("Portal login required (sign in inside the Chrome window)")

    try:
        textarea_count = page.locator("textarea:visible").count()
        if textarea_count > 0:
            alerts.append(f"{textarea_count} custom question textarea(s) visible")
    except Exception:
        pass

    return alerts


def _auto_fill_form(page: Page) -> dict[str, bool]:
    """Best-effort auto-fill of common candidate fields and resume file upload."""
    filled: dict[str, bool] = {}

    filled["full_name"] = _fill_first_matching(
        page,
        [
            "input[name*='full_name' i]",
            "input[name*='fullname' i]",
            "input[placeholder*='Full Name' i]",
            "input[aria-label*='Full Name' i]",
            "input[name='name']",
        ],
        CANDIDATE_PROFILE["full_name"],
    )
    filled["first_name"] = _fill_first_matching(
        page,
        ["input[name*='first' i]", "input[placeholder*='First Name' i]"],
        CANDIDATE_PROFILE["first_name"],
    )
    filled["last_name"] = _fill_first_matching(
        page,
        ["input[name*='last' i]", "input[placeholder*='Last Name' i]"],
        CANDIDATE_PROFILE["last_name"],
    )
    filled["email"] = _fill_first_matching(
        page,
        [
            "input[type='email']",
            "input[name*='email' i]",
            "input[placeholder*='Email' i]",
        ],
        CANDIDATE_PROFILE["email"],
    )
    filled["phone"] = _fill_first_matching(
        page,
        [
            "input[type='tel']",
            "input[name*='phone' i]",
            "input[name*='mobile' i]",
            "input[placeholder*='Phone' i]",
            "input[placeholder*='Mobile' i]",
        ],
        CANDIDATE_PROFILE["phone"],
    )
    filled["location"] = _fill_first_matching(
        page,
        [
            "input[name*='city' i]",
            "input[name*='location' i]",
            "input[placeholder*='City' i]",
            "input[placeholder*='Location' i]",
        ],
        CANDIDATE_PROFILE["city"],
    )
    filled["experience"] = _fill_first_matching(
        page,
        [
            "input[name*='exp' i]",
            "input[placeholder*='Experience' i]",
            "input[aria-label*='years of' i]",
        ],
        CANDIDATE_PROFILE["experience_years"],
    )
    filled["skills"] = _fill_first_matching(
        page,
        [
            "input[name*='skill' i]",
            "input[placeholder*='Skills' i]",
        ],
        ", ".join(CANDIDATE_PROFILE["core_skills"][:7]),
    )

    # Resume upload
    filled["resume_uploaded"] = False
    if RESUME_PATH.exists():
        try:
            file_inputs = page.locator("input[type='file']")
            if file_inputs.count() > 0:
                file_inputs.first.set_input_files(str(RESUME_PATH))
                filled["resume_uploaded"] = True
        except Exception as exc:
            logger.debug("Resume file input upload skipped: %s", exc)

    return filled


def _launch_persistent_browser(playwright, headless: bool = False):
    """Launch Chrome/Chromium with persistent ./chrome_profile directory."""
    CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    common_args = [
        "--disable-blink-features=AutomationControlled",
        "--start-maximized",
    ]
    try:
        return playwright.chromium.launch_persistent_context(
            user_data_dir=str(CHROME_PROFILE_DIR),
            channel="chrome",
            headless=headless,
            args=common_args,
            no_viewport=True,
        )
    except Exception:
        logger.info("System Chrome channel not available; falling back to Playwright Chromium.")
        return playwright.chromium.launch_persistent_context(
            user_data_dir=str(CHROME_PROFILE_DIR),
            headless=headless,
            args=common_args,
            no_viewport=True,
        )


def setup_portal_logins() -> None:
    """Open persistent Chrome profile on LinkedIn, Naukri, and Internshala for manual login."""
    with sync_playwright() as p:
        context = _launch_persistent_browser(p, headless=False)
        for url in (
            "https://www.linkedin.com/login",
            "https://www.naukri.com/nlogin/login",
            "https://internshala.com/login/user",
        ):
            page = context.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
            except Exception as exc:
                logger.warning("Could not load %s: %s", url, exc)

        print("\n" + "=" * 70)
        print("PORTAL LOGIN SETUP MODE")
        print("Sign in to LinkedIn, Naukri, and Internshala in the open Chrome window.")
        print("Your session cookies will persist in ./chrome_profile.")
        print("=" * 70)
        input("Press ENTER here once you finish signing in to close the browser...")
        context.close()


def run_portal_applier(max_links: int = PORTAL_MAX_LINKS_PER_RUN) -> dict[str, int]:
    """Assist with up to 10 portal job applications using persistent Chrome & human review."""
    ensure_tracker_exists()
    logger.info("Starting Module 3: Portal Application Assistant (max_links=%d)...", max_links)

    if not RESUME_PATH.exists():
        logger.warning(
            "Resume file not found at %s. Auto-upload will be skipped until Neel_Pavasiya_Resume.pdf is placed in root.",
            RESUME_PATH,
        )

    rows = load_rows()
    eligible = [
        row
        for row in rows
        if row.get("Mail Sent Status") == STATUS_PENDING
        and row.get("HR Email", "").strip().lower() == "apply via portal"
        and is_valid_url(row.get("Direct Apply Link"))
    ]

    if not eligible:
        logger.info("No Pending 'Apply via Portal' rows with valid URLs found.")
        return {"eligible": 0, "applied": 0, "needs_review": 0, "skipped": 0}

    batch = eligible[:max_links]
    applied_count = 0
    review_count = 0
    skipped_count = 0

    if not sys.stdin.isatty():
        logger.warning(
            "Non-interactive terminal detected; portal assistant requires human-in-the-loop review. "
            "Marking nothing automatically—run portal_applier.py interactively to review & submit."
        )
        return {"eligible": len(eligible), "applied": 0, "needs_review": 0, "skipped": len(batch)}

    with sync_playwright() as p:
        context = _launch_persistent_browser(p, headless=False)
        page = context.pages[0] if context.pages else context.new_page()

        for idx, row in enumerate(batch, start=1):
            company = row["Company Name"]
            title = row["Job Title"]
            url = row["Direct Apply Link"]

            print("\n" + "=" * 72)
            print(f"[{idx}/{len(batch)}] {title} at {company}")
            print(f"URL: {url}")
            print("=" * 72)

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=35000)
                page.wait_for_timeout(2000)
            except PlaywrightTimeoutError:
                logger.warning("Timed out loading %s; flagging Needs Manual Review.", url)
                update_row_status(row["_row_index"], STATUS_NEEDS_REVIEW)
                review_count += 1
                continue
            except Exception as exc:
                logger.error("Failed opening %s: %s", url, exc)
                update_row_status(row["_row_index"], STATUS_NEEDS_REVIEW)
                review_count += 1
                continue

            # Attempt to open Easy Apply / Apply form without submitting
            clicked_apply = False
            for btn_sel in APPLY_BUTTON_SELECTORS:
                try:
                    btn = page.locator(btn_sel).first
                    if btn.count() > 0 and btn.is_visible():
                        btn.click(timeout=4000)
                        page.wait_for_timeout(1500)
                        clicked_apply = True
                        break
                except Exception:
                    continue

            fill_summary = _auto_fill_form(page)
            safeguard_alerts = _detect_captcha_or_screening(page)

            print(f"Clicked Apply button: {clicked_apply}")
            print(f"Auto-fill summary:    { {k: v for k, v in fill_summary.items() if v} }")
            if safeguard_alerts:
                print("HUMAN SAFEGUARD ALERTS:")
                for alert in safeguard_alerts:
                    print(f"  - {alert}")

            print(
                "\nACTION REQUIRED: Review the form in the Chrome window, complete any custom "
                "questions or CAPTCHA, and click Submit if ready."
            )
            choice = input(
                "Update tracker -> [A] Applied via Portal | [M] Needs Manual Review | [S] Skip (Pending): "
            ).strip().lower()

            if choice == "a":
                update_row_status(row["_row_index"], STATUS_APPLIED_PORTAL)
                applied_count += 1
            elif choice == "m":
                update_row_status(row["_row_index"], STATUS_NEEDS_REVIEW)
                review_count += 1
            else:
                skipped_count += 1
                logger.info("Skipped row %d (%s - %s); status remains Pending.", row["_row_index"], company, title)

        context.close()

    logger.info(
        "Portal assistant complete: eligible=%d, applied=%d, needs_review=%d, skipped=%d",
        len(eligible),
        applied_count,
        review_count,
        skipped_count,
    )
    return {
        "eligible": len(eligible),
        "applied": applied_count,
        "needs_review": review_count,
        "skipped": skipped_count,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Playwright portal job application assistant.")
    parser.add_argument(
        "--setup-login",
        action="store_true",
        help="Open persistent Chrome profile to log in to LinkedIn, Naukri, and Internshala.",
    )
    parser.add_argument(
        "--max-links",
        type=int,
        default=PORTAL_MAX_LINKS_PER_RUN,
        help=f"Maximum portal links to process (default {PORTAL_MAX_LINKS_PER_RUN}).",
    )
    args = parser.parse_args()

    if args.setup_login:
        setup_portal_logins()
    else:
        summary = run_portal_applier(max_links=args.max_links)
        print(f"Portal assistant complete: {summary}")
