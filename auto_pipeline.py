"""
Recruitment & Outreach Automation System
Automated One-Click Pipeline Execution Script

Runs complete workflow automatically:
1. Validates / restores LinkedIn Login Session
2. Syncs incoming IMAP replies
3. Scrapes active LinkedIn C2C recruiters for candidate profiles
4. Dispatches personalized Gmail outreach emails
5. Dispatches eligible threaded follow-up emails
6. Generates & updates dark-mode HTML analytics dashboard
"""

import os
import sys
import argparse
from typing import Dict, Any

# Reconfigure stdout/stderr for Windows console unicode support
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from client_config import CLIENTS, CANDIDATE_ROLES
from modules.database import initialize_database, load_recruiters, save_recruiters
from modules.browser import Browser, SESSION_FILE
from modules.linkedin_login import linkedin_login
from modules.linkedin_search import linkedin_search
from modules.linkedin_scraper import linkedin_scraper
from gmail_sender import send_gmail_outreach
from followup_sender import send_threaded_followups
from imap_reply_detector import check_replies
from analytics import export_dark_html_dashboard

def ensure_linkedin_session() -> bool:
    """Verifies LinkedIn session or executes headful login to store session."""
    session_exists = os.path.exists(SESSION_FILE) and os.path.getsize(SESSION_FILE) > 10
    if not session_exists:
        print("\n🔑 LinkedIn session missing or expired. Launching automatic login window...")
        success = linkedin_login()
        if not success:
            print("❌ Automatic login failed or timed out. Please complete login in the opened browser window.")
            return False
    else:
        print("✅ Active LinkedIn session detected.")
    return True

def run_automated_pipeline(test_mode: bool = False, max_emails_per_candidate: int = 5, headful: bool = False, role_override: str = None):
    """Runs end-to-end automated pipeline."""
    print("=" * 70)
    print("🚀 AUTOMATED LINKEDIN & GMAIL OUTREACH PIPELINE")
    print(f" Mode: {'TEST MODE (Simulation)' if test_mode else 'LIVE SEND'}")
    print(f" Browser Window: {'LIVE VISIBLE (Headful)' if headful else 'BACKGROUND (Headless)'}")
    print(f" Max Outreach Emails / Candidate Batch: {max_emails_per_candidate}")
    print("=" * 70)

    # 0. Initialize DB schema
    initialize_database()

    # 1. Ensure Login / Session
    if not ensure_linkedin_session():
        sys.exit(1)

    # 2. Sync Inbox Replies first
    print("\n📬 [Step 1/5] Syncing incoming IMAP replies...")
    try:
        check_replies()
    except Exception as e:
        print(f"⚠️ IMAP Sync Notice: {e}")

    # 3. Scrape & Send Outreach per Candidate
    browser = Browser(headless=not headful, slow_mo=500 if headful else 200)
    try:
        for key, candidate in CLIENTS.items():
            if role_override:
                role_key = role_override
                if role_key in CANDIDATE_ROLES:
                    role_config = CANDIDATE_ROLES[role_key]
                    candidate["primary_role"] = role_config.get("primary_role", role_override.replace("_", " ").title())
                else:
                    candidate["primary_role"] = role_override.replace("_", " ").title()
            else:
                role_key = candidate.get("primary_role_key", "java_developer")
                role_config = CANDIDATE_ROLES.get(role_key, {})
                candidate["primary_role"] = role_config.get("primary_role", "Java Developer")

            candidate["role_key"] = role_key

            print("\n" + "-" * 60)
            print(f"👉 Candidate Profile: {candidate['name']} | Role: {candidate['primary_role']}")
            print("-" * 60)

            # Scraping step
            print("🕷️ [Step 2/5] Searching & Scraping LinkedIn recruiters...")
            try:
                linkedin_search(browser.page, role=candidate["primary_role"])
                scraped = linkedin_scraper(browser.page, role=candidate["primary_role"], role_key=role_key)
                print(f"   scraped {len(scraped)} new recruiter contacts.")
            except Exception as e:
                print(f"⚠️ LinkedIn Scrape Warning: {e}")

            # Outreach step
            print("📧 [Step 3/5] Dispatching outreach emails...")
            df = load_recruiters()
            pending = df[df['email_sent_status'] == 'pending']

            if pending.empty:
                print("   ℹ️ No pending recruiters found in queue to email.")
            else:
                sent_count = 0
                for idx, row in pending.head(max_emails_per_candidate).iterrows():
                    res = send_gmail_outreach(
                        recruiter_email=str(row['recruiter_email']),
                        recruiter_name=str(row['recruiter_name']),
                        job_description=str(row['job_description']),
                        post_url=str(row['post_url']),
                        client_info=candidate,
                        test_mode=test_mode
                    )
                    st = res.get("status")
                    if st in ["sent", "test_mode_success"]:
                        if not test_mode:
                            df.at[idx, 'email_sent_status'] = "sent"
                        sent_count += 1
                    elif st == "skipped":
                        if not test_mode:
                            df.at[idx, 'email_sent_status'] = "skipped"
                    else:
                        if not test_mode:
                            df.at[idx, 'email_sent_status'] = "failed"
                        print(f"   [Error] Could not send email to {row['recruiter_email']}: {res.get('error', st)}")

                save_recruiters(df)
                print(f"   dispatched: {sent_count} outreach emails.")

        # 4. Threaded Follow-ups
        print("\n🔁 [Step 4/5] Checking & dispatching eligible follow-up emails...")
        try:
            send_threaded_followups(days_threshold=7, test_mode=test_mode)
        except Exception as e:
            print(f"⚠️ Follow-up Notice: {e}")

        # 5. Export Analytics
        print("\n📊 [Step 5/5] Generating & updating Analytics Dashboard...")
        dashboard_path = export_dark_html_dashboard()
        print(f"   Dashboard available at: file:///{os.path.abspath(dashboard_path)}")

        print("\n" + "=" * 70)
        print("🎉 AUTOMATED PIPELINE EXECUTION COMPLETED SUCCESSFULLY!")
        print("=" * 70)

    finally:
        browser.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated LinkedIn Outreach Pipeline")
    parser.add_argument("--test", action="store_true", help="Run in test simulation mode without sending real emails")
    parser.add_argument("--headful", "--visible", action="store_true", help="Open visible Chrome browser window so you can watch live")
    parser.add_argument("--role", type=str, help="Target role override (e.g., fullstack_developer, java_developer, python_developer, react_developer, data_engineer, devops_engineer)")
    parser.add_argument("--limit", type=int, default=5, help="Max emails to send per candidate batch (default 5)")
    args = parser.parse_args()

    run_automated_pipeline(test_mode=args.test, max_emails_per_candidate=args.limit, headful=args.headful, role_override=args.role)
