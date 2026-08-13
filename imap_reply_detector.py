"""
IMAP Reply Sync Module
Connects to Gmail IMAP inbox, scans emails since oldest pending outreach,
parses incoming senders, and updates replied = 1 in history database.
"""

import os
import imaplib
import email
from email.utils import parseaddr
from datetime import datetime, timedelta
from typing import List, Set, Dict, Any
from dotenv import load_dotenv

from modules.database import load_history, save_history

load_dotenv()

GMAIL_EMAIL = os.getenv("GMAIL_EMAIL") or os.getenv("EMAIL")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD") or os.getenv("PASSWORD")

def get_oldest_pending_date_str(default_days: int = 30) -> str:
    """Finds the timestamp of the oldest unreplied sent email in history database."""
    df = load_history()
    if df.empty:
        since_date = datetime.now() - timedelta(days=default_days)
        return since_date.strftime("%d-%b-%Y")
        
    pending = df[(df['email_sent_status'] == 'sent') & (df['replied'] == 0)]
    if pending.empty:
        since_date = datetime.now() - timedelta(days=default_days)
        return since_date.strftime("%d-%b-%Y")
        
    min_date = None
    for ts in pending['timestamp']:
        try:
            dt = datetime.strptime(str(ts), "%Y-%m-%d %H:%M:%S")
            if min_date is None or dt < min_date:
                min_date = dt
        except Exception:
            pass
            
    if min_date is None:
        min_date = datetime.now() - timedelta(days=default_days)
        
    return min_date.strftime("%d-%b-%Y")


def check_replies() -> Dict[str, Any]:
    """
    Connects to imap.gmail.com:993, searches INBOX since oldest pending email,
    matches senders against history database, and updates replied flag.
    """
    if not GMAIL_EMAIL or not GMAIL_APP_PASSWORD:
        print("❌ Missing GMAIL_EMAIL or GMAIL_APP_PASSWORD for IMAP authentication.")
        return {"matched": 0, "status": "missing_credentials"}

    df = load_history()
    if df.empty:
        print("ℹ️ History database is empty. No pending emails to sync.")
        return {"matched": 0, "status": "empty_history"}
        
    pending_emails = set(df[df['replied'] == 0]['recruiter_email'].astype(str).str.lower().values)
    if not pending_emails:
        print("✅ No pending unreplied emails found in database.")
        return {"matched": 0, "status": "no_pending"}

    since_str = get_oldest_pending_date_str()
    print(f"\n📬 Connecting to IMAP inbox (imap.gmail.com:993)... Searching SINCE {since_str}")
    
    replied_senders: Set[str] = set()
    
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        mail.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
        mail.select("INBOX", readonly=True)
        
        status, data = mail.search(None, f'(SINCE "{since_str}")')
        if status != "OK" or not data[0]:
            print("ℹ️ No inbox messages found matching search criteria.")
            mail.logout()
            return {"matched": 0, "status": "no_messages"}
            
        msg_ids = data[0].split()
        print(f"📩 Total inbox messages in date window: {len(msg_ids)}. Processing headers in batches...")
        
        # Process in batches of 100
        batch_size = 100
        for i in range(0, len(msg_ids), batch_size):
            batch = msg_ids[i:i + batch_size]
            id_sequence = b",".join(batch)
            res, fetch_data = mail.fetch(id_sequence, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            
            if res != "OK":
                continue
                
            for response_part in fetch_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    from_header = msg.get("From", "")
                    _, sender_email = parseaddr(from_header)
                    if sender_email:
                        sender_clean = sender_email.strip().lower()
                        if sender_clean in pending_emails:
                            replied_senders.add(sender_clean)
                            
        mail.logout()
        
    except Exception as e:
        print(f"❌ IMAP Reply Detection Error: {e}")
        return {"matched": 0, "error": str(e)}

    # Update database
    updated_count = 0
    if replied_senders:
        print(f"\n🎯 Matched {len(replied_senders)} recruiter replies!")
        for idx, row in df.iterrows():
            email_val = str(row.get("recruiter_email", "")).strip().lower()
            if email_val in replied_senders:
                df.at[idx, 'replied'] = 1
                updated_count += 1
                print(f"   --> Marked replied: {email_val}")
                
        save_history(df)

    print(f"✅ IMAP reply detection completed. Total records updated: {updated_count}")
    return {"matched": updated_count, "senders": list(replied_senders)}
