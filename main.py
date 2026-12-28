"""Daily Orchestrator (main.py).

Executes scraper.py -> email_sender.py -> portal_applier.py in sequence and logs
all activity to ./automation.log.
"""

from __future__ import annotations

import argparse
import traceback

from job_config import now_ist, setup_logger
from tracker import ensure_tracker_exists

logger = setup_logger("main")


def main() -> int:
    """Run the daily Mumbai Data & AI job discovery and application pipeline."""
    parser = argparse.ArgumentParser(description="Daily Mumbai Data & AI Job Automation Orchestrator")
    parser.add_argument("--skip-scrape", action="store_true", help="Skip Module 1 (scraper.py)")
    parser.add_argument("--skip-email", action="store_true", help="Skip Module 2 (email_sender.py)")
    parser.add_argument("--skip-portal", action="store_true", help="Skip Module 3 (portal_applier.py)")
    parser.add_argument("--dry-run-email", action="store_true", help="Preview cold emails without sending")
    args = parser.parse_args()

    start_time = now_ist()
    logger.info("=" * 65)
    logger.info("Daily Job Automation Pipeline started at %s IST", start_time.strftime("%Y-%m-%d %H:%M:%S"))
    ensure_tracker_exists()

    exit_code = 0

    if not args.skip_scrape:
        try:
            from scraper import run_scraper

            scrape_summary = run_scraper()
            logger.info("[1/3] Scraper summary: %s", scrape_summary)
        except Exception as exc:
            exit_code = 1
            logger.error("[1/3] Scraper failed: %s\n%s", exc, traceback.format_exc())

    if not args.skip_email:
        try:
            from email_sender import run_email_sender

            email_summary = run_email_sender(dry_run=args.dry_run_email)
            logger.info("[2/3] Email sender summary: %s", email_summary)
        except Exception as exc:
            exit_code = 1
            logger.error("[2/3] Email sender failed: %s\n%s", exc, traceback.format_exc())

    if not args.skip_portal:
        try:
            from portal_applier import run_portal_applier

            portal_summary = run_portal_applier()
            logger.info("[3/3] Portal applier summary: %s", portal_summary)
        except Exception as exc:
            exit_code = 1
            logger.error("[3/3] Portal applier failed: %s\n%s", exc, traceback.format_exc())

    elapsed = (now_ist() - start_time).total_seconds()
    logger.info("Daily Job Automation Pipeline finished in %.1fs (exit_code=%d)", elapsed, exit_code)
    logger.info("=" * 65)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
