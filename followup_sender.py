"""
Threaded Follow-Up Pipeline
Identifies unreplied emails older than X days, configures In-Reply-To / References headers,
generates a 1-2 sentence AI value proposition, and sends threaded follow-ups via SMTP.
"""

import os
import time
import socket
import ssl
import smtplib
import pandas as pd
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from typing import Dict, Any, List
from dotenv import load_dotenv

from modules.database import load_history, save_history
from resume_customizer import call_llm_json

load_dotenv()

GMAIL_EMAIL = os.getenv("GMAIL_EMAIL") or os.getenv("EMAIL")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD") or os.getenv("PASSWORD")


def generate_ai_value_prop(role: str, recruiter_name: str) -> str:
    """Generates a concise 1-2 sentence value proposition tailored to the target role."""
    prompt = f"""
    Write a concise, professional 2-sentence follow-up value proposition for a senior {role} candidate reaching out to recruiter '{recruiter_name}'.
    Focus on immediate availability for US C2C roles, strong microservices/cloud architecture expertise, and zero onboarding friction.
    Return JSON: {{"value_prop": "string"}}
    """
    res = call_llm_json(prompt)
    if res and res.get("value_prop"):
        return res["value_prop"]
        
    return f"I wanted to quickly follow up on my previous note regarding the {role} role. Our engineering background in building scalable cloud microservices aligns seamlessly with your client's needs."


def send_threaded_followups(days_threshold: int = 7, test_mode: bool = False) -> List[Dict[str, Any]]:
    """
    Scans history database for eligible unreplied sent emails and dispatches threaded follow-ups.
    """
    df = load_history()
    if df.empty:
        print("ℹ️ Outreach history database is empty.")
        return []
        
    cutoff_date = datetime.now() - timedelta(days=days_threshold)
    processed_count = 0
    results = []
    
    for idx, row in df.iterrows():
        try:
            status = str(row.get("email_sent_status", "")).lower()
            replied = int(row.get("replied", 0))
            followup_count = int(row.get("followup_count", 0))
            ts_str = str(row.get("timestamp", ""))
            
            if status != "sent" or replied == 1 or followup_count > 0:
                continue
                
            try:
                sent_dt = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
                
            if sent_dt > cutoff_date:
                continue # Not old enough yet
                
            recruiter_name = str(row.get("recruiter_name", "Hiring Manager"))
            recruiter_email = str(row.get("recruiter_email", "")).strip()
            role = str(row.get("role", "Java Developer"))
            candidate_name = str(row.get("candidate", "Candidate Lead"))
            orig_subject = str(row.get("subject", f"C2C {role}"))
            message_id = str(row.get("message_id", ""))
            
            print(f"\n🔄 Preparing threaded follow-up for {recruiter_name} ({recruiter_email})...")
            
            value_prop = generate_ai_value_prop(role, recruiter_name)
            
            followup_subject = orig_subject if orig_subject.startswith("Re: ") else f"Re: {orig_subject}"
            
            body = f"""Hello {recruiter_name if recruiter_name and recruiter_name != 'LinkedIn Recruiter' else 'Recruiter'},

Following up on my email below regarding the {role} position. {value_prop}

Please let me know if you have an open time slot this week to discuss candidate profile details.

Best regards,

{candidate_name}
"""

            if test_mode:
                print(f"🧪 [TEST MODE] Follow-up draft ready for {recruiter_email}")
                results.append({"email": recruiter_email, "status": "test_mode_success"})
                continue

            # Construct MIME with In-Reply-To & References threading headers
            msg = MIMEMultipart()
            msg['From'] = f"{candidate_name} <{GMAIL_EMAIL}>"
            msg['To'] = recruiter_email
            msg['Subject'] = followup_subject
            
            if message_id:
                msg['In-Reply-To'] = message_id
                msg['References'] = message_id
                
            msg.attach(MIMEText(body, 'plain'))
            
            # Connect & Send via SMTP with 4-tier fallback
            sent_ok = False
            # 1. Std 587
            try:
                with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
                    server.ehlo(); server.starttls(); server.ehlo()
                    server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
                    server.sendmail(GMAIL_EMAIL, [recruiter_email], msg.as_string())
                    sent_ok = True
            except Exception:
                pass
            # 2. Std 465
            if not sent_ok:
                try:
                    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
                        server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
                        server.sendmail(GMAIL_EMAIL, [recruiter_email], msg.as_string())
                        sent_ok = True
                except Exception:
                    pass
            # 3. IPv4 587
            if not sent_ok:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(15)
                    sock.connect(("smtp.gmail.com", 587))
                    server = smtplib.SMTP()
                    server._host = "smtp.gmail.com"; server.sock = sock; server.file = sock.makefile('rb')
                    server.getreply(); server.ehlo(); server.starttls(); server.ehlo()
                    server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
                    server.sendmail(GMAIL_EMAIL, [recruiter_email], msg.as_string())
                    server.quit()
                    sent_ok = True
                except Exception:
                    pass
            # 4. IPv4 465
            if not sent_ok:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(15)
                sock.connect(("smtp.gmail.com", 465))
                ctx = ssl.create_default_context()
                ssl_sock = ctx.wrap_socket(sock, server_hostname="smtp.gmail.com")
                server = smtplib.SMTP_SSL()
                server._host = "smtp.gmail.com"; server.sock = ssl_sock; server.file = ssl_sock.makefile('rb')
                server.getreply(); server.ehlo()
                server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
                server.sendmail(GMAIL_EMAIL, [recruiter_email], msg.as_string())
                server.quit()
                sent_ok = True
            
            # Update history row
            df.at[idx, 'followup_count'] = followup_count + 1
            df.at[idx, 'last_followup_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            processed_count += 1
            results.append({"email": recruiter_email, "status": "sent"})
            print(f"✅ Threaded follow-up sent to {recruiter_email}")
            
            time.sleep(3) # anti-throttling
            
        except Exception as e:
            print(f"❌ Error sending follow-up to row #{idx}: {e}")
            
    if processed_count > 0 and not test_mode:
        save_history(df)
        
    print(f"\n✅ Total follow-ups processed: {processed_count}")
    return results
