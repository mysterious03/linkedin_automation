"""
Gmail Outreach Sender Module
Handles position-specific dynamic email subjects, structured HTML/Plain email bodies,
dynamic tech hook generation, SMTP SSL/STARTTLS negotiation, attachment MIME creation,
de-duplication, anti-throttling delay, and outreach logging.
"""

import os
import re
import time
import socket
import ssl
import smtplib
import random
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from modules.database import is_already_contacted, add_history_record
from modules.email_extractor import clean_job_description
from resume_customizer import customize_resume

load_dotenv()

GMAIL_EMAIL = os.getenv("GMAIL_EMAIL") or os.getenv("EMAIL")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD") or os.getenv("PASSWORD")

# Array of technology keywords for dynamic hook extraction
JD_KEYWORDS = [
    "java", "spring boot", "spring", "microservices", "hibernate", "jpa", "kafka", 
    "rabbitmq", "postgresql", "mysql", "oracle", "mongodb", "aws", "azure", "gcp", 
    "docker", "kubernetes", "rest api", "graphql", "python", "django", "fastapi", 
    "flask", "data science", "machine learning", "pandas", "numpy", "pytorch", 
    "tensorflow", "react", "react.js", "angular", "vue", "typescript", "javascript", 
    "node.js", "express", "html5", "css3", "tailwind", "redux", "next.js", "ci/cd", 
    "jenkins", "github actions", "git", "linux", "redis", "elasticsearch", "spark", 
    "pyspark", "hadoop", "snowflake", "bigquery", "airflow", "terraform", "ansible"
]

def extract_jd_tech_hooks(job_description: str) -> str:
    """Scans job description text to extract matched technologies and generate a tailored hook."""
    if not job_description:
        return "My hands-on experience in enterprise software engineering maps directly to your project requirements."
        
    jd_lower = job_description.lower()
    matched_techs = []
    
    for kw in JD_KEYWORDS:
        pattern = r'\b' + re.escape(kw) + r'\b'
        if re.search(pattern, jd_lower):
            formatted_kw = kw.title() if kw not in ["aws", "gcp", "ci/cd", "api", "jpa", "css3", "html5"] else kw.upper()
            if formatted_kw not in matched_techs:
                matched_techs.append(formatted_kw)
                if len(matched_techs) == 4:
                    break
                    
    if len(matched_techs) >= 2:
        tech_list_str = ", ".join(matched_techs[:-1]) + f" and {matched_techs[-1]}"
        return f"My extensive hands-on expertise with {tech_list_str} maps directly to what you are looking for in this role."
    elif len(matched_techs) == 1:
        return f"My extensive hands-on experience with {matched_techs[0]} aligns perfectly with the core requirements of this position."
    else:
        return "My hands-on background in full-lifecycle software development maps directly to your project goals."


def generate_position_subject(target_role: str, candidate_name: str, job_description: str) -> str:
    """Generates email subject line: Submission for <Job Title> | C2C Consultant"""
    clean_role = target_role.strip()
    return f"Submission for {clean_role} | C2C Consultant"


def send_gmail_outreach(
    recruiter_email: str,
    recruiter_name: str,
    job_description: str,
    post_url: str,
    client_info: Dict[str, Any],
    test_mode: bool = False
) -> Dict[str, Any]:
    """Sends personalized, structured outreach email via Gmail SMTP."""
    candidate_name = client_info.get("name", "Candidate Lead")
    candidate_email = client_info.get("email", GMAIL_EMAIL)
    target_role = client_info.get("primary_role", "Software Engineer")
    resume_template = client_info.get("resume_path", "clients/default_resume.docx")
    
    recruiter_email_clean = recruiter_email.strip().lower()
    
    # 1. De-duplication check
    if is_already_contacted(candidate_name, recruiter_email_clean):
        print(f"[Skip] Candidate '{candidate_name}' has already emailed recruiter: {recruiter_email_clean}")
        return {"status": "skipped", "reason": "already_contacted"}
        
    if test_mode:
        print(f"[TEST MODE] Would send tailored outreach email to: {recruiter_email_clean} for role '{target_role}'")
        return {"status": "test_mode_success"}

    load_dotenv(override=True)
    gmail_sender_email = os.getenv("GMAIL_EMAIL") or os.getenv("EMAIL") or GMAIL_EMAIL
    gmail_app_password = os.getenv("GMAIL_APP_PASSWORD") or os.getenv("PASSWORD") or GMAIL_APP_PASSWORD

    if not gmail_sender_email or not gmail_app_password:
        raise ValueError("Missing GMAIL_EMAIL or GMAIL_APP_PASSWORD in .env file.")

    # 2. Tailor resume for position
    print(f"[Resume] Customizing resume for role '{target_role}' (Candidate: {candidate_name})...")
    pdf_resume_path = customize_resume(
        resume_path=resume_template,
        job_description=job_description,
        candidate_name=candidate_name,
        target_role=target_role
    )
    
    # 3. Dynamic Subject Line & Tech Hook
    tech_hook = extract_jd_tech_hooks(job_description)
    subject = generate_position_subject(target_role, candidate_name, job_description)

    # --- Recruiter greeting name (robust: handle nan, slug names, LinkedIn Recruiter, empty) ---
    _bad_names = {'linkedin recruiter', 'recruiter', 'nan', 'n/a', 'hiring team', '', 'none'}
    _raw_name = (recruiter_name or '').strip()
    _name_lower = _raw_name.lower()

    first_name = ''
    if _name_lower not in _bad_names:
        # Extract the first token that looks like a real name (letters only, 2+ chars)
        for tok in _raw_name.split():
            _clean_tok = re.sub(r'[^A-Za-z]', '', tok)
            if len(_clean_tok) >= 2:
                first_name = _clean_tok.capitalize()
                break

    # Fallback: try to derive a first name from the recruiter's email address
    # e.g. sheik.peerbhi@technipros.com → "Sheik",  john_doe@co.com → "John"
    if not first_name and recruiter_email:
        try:
            _local = recruiter_email.split('@')[0]           # e.g. "sheik.peerbhi"
            _first_token = re.split(r'[._\-]', _local)[0]   # → "sheik"
            _first_token = re.sub(r'\d+', '', _first_token).strip()
            if len(_first_token) >= 2:
                first_name = _first_token.capitalize()
        except Exception:
            pass

    greeting = f"Hello {first_name}," if first_name else "Hello,"


    # --- Validate post URL (only use real LinkedIn URLs) ---
    _valid_post_url = (
        post_url.strip()
        if post_url
            and post_url not in ('nan', 'N/A', '', 'None')
            and post_url.strip().startswith('https://')
            and 'linkedin.com' in post_url
        else ''
    )

    # --- Format & polish the cleaned Job Description ---
    cleaned_jd = clean_job_description(job_description)
    jd_snippet = cleaned_jd if cleaned_jd else (job_description.strip() if job_description and job_description != "nan" else "N/A")

    # Plain text email body
    plain_body = f"""{greeting}

Hope you are doing well.

I came across your hiring post regarding the {target_role} position. {tech_hook}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 Job Requirement Details:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{jd_snippet}
{(chr(10) + '🔗 Original Post: ' + _valid_post_url) if _valid_post_url else ''}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Candidate Profile:
  • Name            : {candidate_name}
  • Primary Role    : {target_role}
  • Experience      : {client_info.get('experience', '7+ Years')}
  • Work Auth       : {client_info.get('work_auth', 'C2C')}
  • Location        : {client_info.get('location', 'Dallas, TX')} (Open to Relocation: {client_info.get('relocation', 'Yes')})
  • Availability    : {client_info.get('availability', 'Immediate')}

I have attached my updated, tailored resume for your review. Please let me know if we can schedule a brief call to discuss this opportunity.

Best regards,
{candidate_name}
Email: {candidate_email}
LinkedIn: {client_info.get('linkedin', '')}
"""

    # HTML Email Body
    post_link_html = (
        f'<div class="post-link">🔗 <strong>LinkedIn Post:</strong> '
        f'<a href="{_valid_post_url}" target="_blank">{_valid_post_url}</a></div>'
        if _valid_post_url else ''
    )

    # Polish JD: render line breaks as <br> tags in HTML
    jd_html = jd_snippet.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('\n', '<br>')

    html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6; color: #2C3E50; max-width: 620px; margin: 0 auto; padding: 20px; }}
    .header-bar {{ background: linear-gradient(135deg, #1F4E79, #2E86C1); color: #ffffff; padding: 18px 22px; border-radius: 8px 8px 0 0; }}
    .header-bar h2 {{ margin: 0; font-size: 18px; font-weight: 700; letter-spacing: 0.3px; }}
    .header-bar p {{ margin: 4px 0 0; font-size: 13px; opacity: 0.85; }}
    .content {{ background: #FFFFFF; border: 1px solid #D9E2EC; padding: 24px; border-radius: 0 0 8px 8px; }}
    .hook-box {{ background-color: #EBF8FF; border-left: 4px solid #3182CE; padding: 12px 16px; margin: 16px 0; font-style: italic; color: #2B6CB0; border-radius: 0 4px 4px 0; }}
    .jd-section {{ margin: 18px 0; }}
    .jd-title {{ font-weight: 700; font-size: 14px; color: #1F4E79; border-bottom: 2px solid #BEE3F8; padding-bottom: 4px; margin-bottom: 10px; }}
    .jd-box {{ background-color: #F8FAFC; border: 1px solid #E2E8F0; padding: 14px 16px; border-radius: 6px; font-size: 13.5px; color: #2D3748; line-height: 1.75; }}
    .post-link {{ font-size: 13px; margin: 10px 0 16px; }}
    .post-link a {{ color: #2E86C1; }}
    .details-table {{ width: 100%; border-collapse: collapse; margin: 18px 0; background: #ffffff; border-radius: 6px; overflow: hidden; border: 1px solid #E2E8F0; }}
    .details-table td {{ padding: 10px 14px; font-size: 13.5px; border-bottom: 1px solid #EDF2F7; }}
    .details-table td.label {{ font-weight: 600; color: #4A5568; width: 36%; background: #F7FAFC; }}
    .avail {{ color: #276749; font-weight: 700; }}
    .footer-sig {{ margin-top: 22px; padding-top: 14px; border-top: 1px solid #E2E8F0; font-size: 13px; color: #4A5568; }}
  </style>
</head>
<body>
  <div class="header-bar">
    <h2>Candidate Submission: {target_role}</h2>
    <p>Tailored outreach from {candidate_name}</p>
  </div>
  <div class="content">
    <p>{greeting}</p>
    <p>I hope this email finds you well. I came across your LinkedIn posting for the <strong>{target_role}</strong> position and wanted to share a strong candidate profile.</p>

    <div class="hook-box">{tech_hook}</div>

    <div class="jd-section">
      <div class="jd-title">📌 Job Requirement / Position Details</div>
      <div class="jd-box">{jd_html}</div>
    </div>

    {post_link_html}

    <table class="details-table">
      <tr><td class="label">Candidate Name</td><td><strong>{candidate_name}</strong></td></tr>
      <tr><td class="label">Primary Role</td><td>{target_role}</td></tr>
      <tr><td class="label">Experience</td><td>{client_info.get('experience', '7+ Years')}</td></tr>
      <tr><td class="label">Work Authorization</td><td><strong>{client_info.get('work_auth', 'C2C')}</strong></td></tr>
      <tr><td class="label">Location / Relocation</td><td>{client_info.get('location', 'Dallas, TX')} &nbsp;(Open to Relocation: {client_info.get('relocation', 'Yes')})</td></tr>
      <tr><td class="label">Availability</td><td><span class="avail">{client_info.get('availability', 'Immediate')}</span></td></tr>
    </table>

    <p>I have attached the updated resume tailored specifically for this role. I would welcome a brief conversation to discuss how this candidate's background aligns with your project goals.</p>

    <div class="footer-sig">
      <strong>{candidate_name}</strong><br>
      Email: <a href="mailto:{candidate_email}">{candidate_email}</a><br>
      LinkedIn: <a href="{client_info.get('linkedin', '#')}">{client_info.get('linkedin', 'View Profile')}</a>
    </div>
  </div>
</body>
</html>
"""

    # 4. Construct Multipart MIME Message
    msg = MIMEMultipart('alternative')
    msg['From'] = f"{candidate_name} <{GMAIL_EMAIL}>"
    msg['To'] = recruiter_email_clean
    msg['Subject'] = subject
    
    if candidate_email and candidate_email != GMAIL_EMAIL:
        msg['Cc'] = candidate_email

    msg.attach(MIMEText(plain_body, 'plain'))
    msg.attach(MIMEText(html_body, 'html'))
    
    # Create main container for attachment
    outer_msg = MIMEMultipart('mixed')
    outer_msg['From'] = msg['From']
    outer_msg['To'] = msg['To']
    outer_msg['Subject'] = msg['Subject']
    if 'Cc' in msg: outer_msg['Cc'] = msg['Cc']
    
    outer_msg.attach(msg)
    
    # Attach Resume PDF or DOCX
    if os.path.exists(pdf_resume_path):
        filename = os.path.basename(pdf_resume_path)
        mime_type = "application/pdf" if pdf_resume_path.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        with open(pdf_resume_path, "rb") as f:
            attach = MIMEApplication(f.read(), _subtype="pdf" if pdf_resume_path.endswith(".pdf") else "docx")
            attach.add_header('Content-Disposition', 'attachment', filename=filename)
            outer_msg.attach(attach)

    # 5. Robust SMTP Connection (4-tier Fallback: Std 587 -> Std 465 -> IPv4 587 -> IPv4 465)
    sent_successfully = False
    message_id = ""
    recipients = [recruiter_email_clean]
    if candidate_email and candidate_email != gmail_sender_email:
        recipients.append(candidate_email)

    errors = []
    
    # Attempt 1: Standard STARTTLS Port 587
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(gmail_sender_email, gmail_app_password)
            server.sendmail(gmail_sender_email, recipients, outer_msg.as_string())
            message_id = outer_msg.get("Message-ID", f"<{time.time()}@{gmail_sender_email.split('@')[-1]}>")
            sent_successfully = True
    except Exception as e1:
        errors.append(f"Standard 587: {e1}")
        print(f"[SMTP Notice] Standard 587 failed: {e1}. Trying Standard 465...")

    # Attempt 2: Standard SSL Port 465
    if not sent_successfully:
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server_ssl:
                server_ssl.login(gmail_sender_email, gmail_app_password)
                server_ssl.sendmail(gmail_sender_email, recipients, outer_msg.as_string())
                message_id = outer_msg.get("Message-ID", f"<{time.time()}@{gmail_sender_email.split('@')[-1]}>")
                sent_successfully = True
        except Exception as e2:
            errors.append(f"Standard 465: {e2}")
            print(f"[SMTP Notice] Standard 465 failed: {e2}. Trying Forced IPv4 587...")

    # Attempt 3: Forced IPv4 STARTTLS Port 587 (bypasses broken IPv6 DNS/routing)
    if not sent_successfully:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(20)
            sock.connect(("smtp.gmail.com", 587))
            server = smtplib.SMTP()
            server._host = "smtp.gmail.com"
            server.sock = sock
            server.file = sock.makefile('rb')
            server.getreply()
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(gmail_sender_email, gmail_app_password)
            server.sendmail(gmail_sender_email, recipients, outer_msg.as_string())
            message_id = outer_msg.get("Message-ID", f"<{time.time()}@{gmail_sender_email.split('@')[-1]}>")
            sent_successfully = True
            server.quit()
        except Exception as e3:
            errors.append(f"IPv4 587: {e3}")
            print(f"[SMTP Notice] Forced IPv4 587 failed: {e3}. Trying Forced IPv4 465...")

    # Attempt 4: Forced IPv4 SSL Port 465
    if not sent_successfully:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(20)
            sock.connect(("smtp.gmail.com", 465))
            ctx = ssl.create_default_context()
            ssl_sock = ctx.wrap_socket(sock, server_hostname="smtp.gmail.com")
            server_ssl = smtplib.SMTP_SSL()
            server_ssl._host = "smtp.gmail.com"
            server_ssl.sock = ssl_sock
            server_ssl.file = ssl_sock.makefile('rb')
            server_ssl.getreply()
            server_ssl.ehlo()
            server_ssl.login(gmail_sender_email, gmail_app_password)
            server_ssl.sendmail(gmail_sender_email, recipients, outer_msg.as_string())
            message_id = outer_msg.get("Message-ID", f"<{time.time()}@{gmail_sender_email.split('@')[-1]}>")
            sent_successfully = True
            server_ssl.quit()
        except Exception as e4:
            errors.append(f"IPv4 465: {e4}")

    if not sent_successfully:
        last_error = " | ".join(errors)
        print(f"[SMTP Error] All SMTP attempts failed: {last_error}")
        return {"status": "failed", "error": last_error}

    # Anti-throttling delay
    time.sleep(3)
    
    if sent_successfully:
        record = {
            "recruiter_name": recruiter_name,
            "recruiter_email": recruiter_email_clean,
            "role": target_role,
            "post_url": post_url,
            "candidate": candidate_name,
            "email_sent_status": "sent",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "subject": subject,
            "message_id": message_id,
            "followup_count": 0,
            "last_followup_at": "",
            "replied": 0
        }
        add_history_record(record)
        print(f"[SENT] Dispatched tailored outreach to {recruiter_name} ({recruiter_email_clean}) for role '{target_role}'")
        return {"status": "sent", "message_id": message_id}
        
    return {"status": "failed"}
