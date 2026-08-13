"""
Recruitment & Outreach Automation System
Main Interactive CLI Entry Point & Pipeline Orchestrator
"""

import os
import sys
import time
import pandas as pd
from typing import Dict, Any

# Reconfigure stdout/stderr for Windows console unicode support
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from client_config import CLIENTS, CANDIDATE_ROLES, DEFAULT_CLIENT_KEY
from modules.database import initialize_database, load_recruiters, save_recruiters, load_history
from modules.browser import Browser, SESSION_FILE
from modules.linkedin_login import linkedin_login
from modules.linkedin_search import linkedin_search
from modules.linkedin_scraper import linkedin_scraper
from gmail_sender import send_gmail_outreach
from followup_sender import send_threaded_followups
from imap_reply_detector import check_replies
from analytics import export_dark_html_dashboard, generate_analytics_data

# Ensure data directories exist and CSV schemas are aligned
initialize_database()

def print_banner():
    """Prints ASCII banner for CLI console."""
    print("=" * 70)
    print(" 🚀 LINKEDIN & GMAIL RECRUITMENT OUTREACH AUTOMATION SYSTEM")
    print(" Client Application Mode | US C2C Outreach Pipeline")
    print("=" * 70)

def validate_setup() -> bool:
    """Validates .env configuration and session state."""
    load_dotenv_res = True
    gmail_email = os.getenv("GMAIL_EMAIL") or os.getenv("EMAIL")
    gmail_pass = os.getenv("GMAIL_APP_PASSWORD") or os.getenv("PASSWORD")
    
    print("\n🔍 --- System Environment Validation ---")
    if not gmail_email or not gmail_pass:
        print("⚠️ Warning: GMAIL_EMAIL or GMAIL_APP_PASSWORD not set in .env")
        load_dotenv_res = False
    else:
        print(f"  • Gmail Account: {gmail_email}")
        
    session_exists = os.path.exists(SESSION_FILE) and os.path.getsize(SESSION_FILE) > 10
    print(f"  • LinkedIn Session File: {'✅ Ready' if session_exists else '⚠️ Not logged in (Run Option 2)'}")
    
    ai_keys = [k for k in ["GEMINI_API_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY"] if os.getenv(k)]
    print(f"  • Configured AI Key(s): {', '.join(ai_keys) if ai_keys else '⚠️ None (Using smart fallback)'}")
    print("-" * 50)
    return load_dotenv_res and session_exists

def select_candidate_and_role() -> Dict[str, Any]:
    """Displays CLI candidate selection menu and allows custom typed target role."""
    print("\n👥 Candidate Profile Selection:")
    client_keys = list(CLIENTS.keys())
    for idx, key in enumerate(client_keys, 1):
        info = CLIENTS[key]
        print(f"  [{idx}] {info['name']} ({info['primary_role_key']}) - {info['email']}")
        
    choice = input("\nEnter candidate number (default 1): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(client_keys):
        selected_key = client_keys[int(choice) - 1]
    else:
        selected_key = DEFAULT_CLIENT_KEY
        
    profile = CLIENTS[selected_key].copy()
    
    print("\n🎯 Target Role Selection:")
    print("Available presets:")
    role_preset_keys = list(CANDIDATE_ROLES.keys())
    for idx, rk in enumerate(role_preset_keys, 1):
        print(f"  [{idx}] {CANDIDATE_ROLES[rk]['primary_role']}")
    print("  [C] Custom Role (Type your own role)")
    
    r_choice = input("\nSelect role preset [1-7] or type custom role directly: ").strip()
    
    if r_choice.isdigit() and 1 <= int(r_choice) <= len(role_preset_keys):
        preset_key = role_preset_keys[int(r_choice) - 1]
        role_config = CANDIDATE_ROLES[preset_key]
        profile["primary_role"] = role_config["primary_role"]
        profile["role_key"] = preset_key
    elif r_choice.upper() == "C" or r_choice != "":
        custom_role = input("Enter custom role title (e.g. 'Senior Python Developer'): ").strip() if r_choice.upper() == "C" else r_choice
        if custom_role:
            profile["primary_role"] = custom_role.title()
            profile["role_key"] = custom_role.lower().replace(" ", "_")
        else:
            profile["primary_role"] = "Java Developer"
            profile["role_key"] = "java_developer"
    else:
        profile["primary_role"] = "Java Developer"
        profile["role_key"] = "java_developer"
        
    print(f"\n--> Active Selection: {profile['name']} | Target Role: '{profile['primary_role']}'")
    return profile

def option_1_inspect_recruiters():
    """Option 1: Inspect/Verify recruiters in recruiters.csv."""
    df = load_recruiters()
    print("\n📋 --- Current Scraped Recruiters Database ---")
    if df.empty:
        print("No recruiters scraped yet. Run Option 3 or Option 8 to scrape LinkedIn.")
        return
        
    print(f"Total Records: {len(df)}")
    print(df[['recruiter_name', 'recruiter_email', 'role', 'email_sent_status', 'timestamp']].head(20).to_string())

def option_2_setup_linkedin_login():
    """Option 2: Setup/Test LinkedIn Login Session."""
    print("\n🔑 Launching visible browser to set up and save LinkedIn login session...")
    success = linkedin_login()
    if success:
        print("✅ Session saved to session/storage_state.json")

def option_3_scrape_recruiters(candidate_profile: Dict[str, Any]):
    """Option 3: Scrape LinkedIn Recruiters for candidate."""
    role_name = candidate_profile.get("primary_role", "Java Developer")
    role_key = candidate_profile.get("role_key", "java_developer")
    
    print(f"\n🕷️ Initiating LinkedIn Scraper for '{role_name}'...")
    view_mode = input("Watch browser scraping live on screen? [Y/n]: ").strip().lower()
    headless = (view_mode == 'n')
    
    browser = Browser(headless=headless, slow_mo=500 if not headless else 200)
    try:
        linkedin_search(browser.page, role=role_name)
        new_records = linkedin_scraper(browser.page, role=role_name, role_key=role_key)
        print(f"\n🎉 Scraping Completed! Found {len(new_records)} verified job recruiter contacts for '{role_name}'.")
    finally:
        browser.close()

def option_4_approve_and_send_outreach(candidate_profile: Dict[str, Any]):
    """Option 4: Send outreach emails to N pending scraped recruiters (user picks batch size, max 20)."""
    df = load_recruiters()
    pending = df[df['email_sent_status'] == 'pending']

    if pending.empty:
        print("\nℹ️ No pending recruiters found in queue. Scrape new records first (Option 3).")
        return

    total_available = len(pending)
    print(f"\n📬 {total_available} pending recruiter(s) ready to receive outreach.")
    print(pending[['recruiter_name', 'recruiter_email', 'role']].to_string())
    print("-" * 60)

    # Ask how many to send — capped at min(20, total_available)
    cap = min(20, total_available)
    limit_input = input(f"\nHow many emails to send? (1–{cap}, default {cap}): ").strip()
    limit = int(limit_input) if limit_input.isdigit() and 1 <= int(limit_input) <= cap else cap
    print(f"\n🚀 Sending outreach to {limit} recruiter(s)...")

    sent_count = 0
    failed_count = 0
    for idx, row in pending.head(limit).iterrows():
        rec_email = str(row['recruiter_email'])
        rec_name  = str(row['recruiter_name'])
        jd        = str(row['job_description'])
        p_url     = str(row['post_url'])

        print(f"\n📤 [{sent_count + failed_count + 1}/{limit}] Sending to {rec_name} <{rec_email}>...")
        try:
            res = send_gmail_outreach(
                recruiter_email=rec_email,
                recruiter_name=rec_name,
                job_description=jd,
                post_url=p_url,
                client_info=candidate_profile,
                test_mode=False
            )
            st = res.get("status")
            if st == "sent":
                df.at[idx, 'email_sent_status'] = "sent"
                sent_count += 1
                print(f"   ✅ Sent successfully.")
            elif st == "skipped":
                df.at[idx, 'email_sent_status'] = "skipped"
                print(f"   ⏩ Skipped (already contacted).")
            else:
                df.at[idx, 'email_sent_status'] = "failed"
                failed_count += 1
                print(f"   ❌ Failed: {res}")
        except Exception as e:
            df.at[idx, 'email_sent_status'] = "failed"
            failed_count += 1
            print(f"   ❌ Error sending to {rec_email}: {e}")

        time.sleep(2)  # Anti-throttle delay

    save_recruiters(df)
    print(f"\n✅ Outreach Completed — Sent: {sent_count} | Failed: {failed_count} | Batch: {limit}")

def option_5_scrape_and_send_one_click(candidate_profile: Dict[str, Any]):
    """Option 5: Scrape LinkedIn then auto-send outreach to ALL scraped recruiters (no limits, no confirmation)."""
    role_name = candidate_profile.get("primary_role", "Java Developer")
    role_key  = candidate_profile.get("role_key", "java_developer")

    print(f"\n⚡ --- ONE-CLICK SCRAPE & AUTO-SEND FOR '{role_name}' ---")
    view_mode = input("Watch browser scraping live on screen? [Y/n]: ").strip().lower()
    headless = (view_mode == 'n')

    # Step 1: Scrape
    print("\n🕷️ [Step 1/2] Searching & Scraping LinkedIn recruiters...")
    try:
        browser = Browser(headless=headless, slow_mo=500 if not headless else 200)
        try:
            linkedin_search(browser.page, role=role_name)
            new_records = linkedin_scraper(browser.page, role=role_name, role_key=role_key)
            print(f"   ✅ Scraped {len(new_records)} new recruiter contact(s).")
        finally:
            browser.close()
    except Exception as e:
        print(f"⚠️ Notice during LinkedIn scrape: {e}")
        print("   Proceeding to send outreach from existing database queue...")

    # Step 2: Ask batch size, then send
    print("\n📧 [Step 2/2] Dispatching outreach emails...")
    df = load_recruiters()
    pending = df[df['email_sent_status'] == 'pending']

    if pending.empty:
        print("\nℹ️ No pending recruiters found in queue.")
        return

    total_available = len(pending)
    cap = min(20, total_available)
    limit_input = input(f"\nHow many emails to send? (1–{cap}, default {cap}): ").strip()
    limit = int(limit_input) if limit_input.isdigit() and 1 <= int(limit_input) <= cap else cap
    print(f"\n   📋 Sending to {limit} of {total_available} recruiter(s)...")

    sent_count = 0
    failed_count = 0
    for idx, row in pending.head(limit).iterrows():
        rec_email = str(row['recruiter_email'])
        rec_name  = str(row['recruiter_name'])
        print(f"\n   📤 [{sent_count + failed_count + 1}/{limit}] Sending to {rec_name} <{rec_email}>...")
        try:
            res = send_gmail_outreach(
                recruiter_email=rec_email,
                recruiter_name=rec_name,
                job_description=str(row['job_description']),
                post_url=str(row['post_url']),
                client_info=candidate_profile,
                test_mode=False
            )
            st = res.get("status")
            if st == "sent":
                df.at[idx, 'email_sent_status'] = "sent"
                sent_count += 1
                print(f"      ✅ Sent.")
            elif st == "skipped":
                df.at[idx, 'email_sent_status'] = "skipped"
                print(f"      ⏩ Skipped (already contacted).")
            else:
                df.at[idx, 'email_sent_status'] = "failed"
                failed_count += 1
                print(f"      ❌ Failed: {res}")
        except Exception as e:
            df.at[idx, 'email_sent_status'] = "failed"
            failed_count += 1
            print(f"      ❌ Error: {e}")

        time.sleep(2)  # Anti-throttle delay between sends

    save_recruiters(df)
    export_dark_html_dashboard()
    print(f"\n🎉 Pipeline Done! Sent: {sent_count} | Failed: {failed_count} | Batch: {limit} (Role: '{role_name}')")

def option_6_send_followups():
    """Option 6: Send Threaded Follow-Ups."""
    days = input("\nEnter threshold days since initial email (default 7): ").strip()
    threshold = int(days) if days.isdigit() else 7
    mode = input("Select Mode: [1] Live  [2] Test Mode: ").strip()
    send_threaded_followups(days_threshold=threshold, test_mode=(mode == "2"))

def option_7_sync_replies():
    """Option 7: Sync Inbox Replies via IMAP."""
    check_replies()

def option_8_generate_analytics():
    """Option 8: Generate Analytics Dashboard."""
    path = export_dark_html_dashboard()
    print(f"\n📊 Analytics Report Dashboard generated at: file:///{os.path.abspath(path)}")

def main_menu():
    """Main CLI Menu Loop."""
    validate_setup()
    
    while True:
        print_banner()
        print("  [1] Inspect / Verify Pending Scraped Recruiters")
        print("  [2] Setup / Test LinkedIn Login Session (session.json)")
        print("  [3] Scrape LinkedIn Job Posts for Role (Headful/Headless)")
        print("  [4] 📬 Auto-Send Outreach to ALL Pending Scraped Recruiters")
        print("  [5] ⚡ One-Click: Scrape & Send Outreach for Role")
        print("  [6] Send Threaded Follow-Up Emails (In-Reply-To)")
        print("  [7] Sync Inbox Replies via IMAP")
        print("  [8] Generate Dark-Themed Analytics HTML Dashboard")
        print("  [0] Exit")
        print("=" * 70)
        
        choice = input("Enter option [0-8]: ").strip()
        
        if choice == "1":
            option_1_inspect_recruiters()
        elif choice == "2":
            option_2_setup_linkedin_login()
        elif choice == "3":
            cand = select_candidate_and_role()
            option_3_scrape_recruiters(cand)
        elif choice == "4":
            cand = select_candidate_and_role()
            option_4_approve_and_send_outreach(cand)
        elif choice == "5":
            cand = select_candidate_and_role()
            option_5_scrape_and_send_one_click(cand)
        elif choice == "6":
            option_6_send_followups()
        elif choice == "7":
            option_7_sync_replies()
        elif choice == "8":
            option_8_generate_analytics()
        elif choice == "0":
            print("\nExiting. Goodbye!")
            sys.exit(0)
        else:
            print("\n⚠️ Invalid selection. Please enter 0 through 8.")
            
        input("\nPress Enter to return to main menu...")

if __name__ == "__main__":
    main_menu()