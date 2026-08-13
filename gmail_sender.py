"""
Gmail Outreach Sender Module
Handles position-specific dynamic email subjects, structured HTML/Plain email bodies,
AI-powered JD summarization, SMTP SSL/STARTTLS negotiation, attachment MIME creation,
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
from resume_customizer import customize_resume, call_llm_json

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


def summarize_jd_with_ai(job_description: str, target_role: str) -> str:
    """
    Uses the LLM to summarize the raw job description into 3-5 clean bullet points.
    Falls back to a truncated cleaned version if the AI call fails.
    """
    if not job_description or job_description.strip() in ('', 'nan', 'N/A'):
        return "N/A"

    # Truncate input to avoid token overflows (keep first 1800 chars)
    jd_input = job_description.strip()[:1800]

    prompt = f"""
You are a professional technical recruiter. Summarize the following job description for a {target_role} role into exactly 3 to 5 concise bullet points.

Rules:
- Each bullet must start with a dash and a space ("- ")
- Focus only on: required skills/technologies, years of experience, location/remote, visa/work auth requirements, and key responsibilities
- Omit marketing language, company branding, hashtags, and recruiter services
- Keep each bullet under 15 words
- Return ONLY the bullet points, nothing else

Job Description:
{jd_input}

Return JSON: {{"summary": "- bullet1\n- bullet2\n- bullet3"}}
"""
    try:
        res = call_llm_json(prompt)
        if res and res.get("summary"):
            return res["summary"].strip()
    except Exception:
        pass

    # Fallback: clean and truncate raw JD
    cleaned = clean_job_description(job_description)
    if cleaned:
        lines = [ln.strip() for ln in cleaned.split('\n') if ln.strip()][:5]
        return '\n'.join(f'- {ln}' for ln in lines)
    return job_description.strip()[:400]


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

    # --- Summarize JD using AI instead of raw copy-paste ---
    print(f"[JD] Summarizing job description with AI...")
    jd_summary = summarize_jd_with_ai(job_description, target_role)

    # --- Plain text email body (matches sample format exactly) ---
    _recruiter_display = recruiter_name.strip() if recruiter_name and recruiter_name.strip().lower() not in ('nan', 'n/a', '', 'none', 'recruiter', 'linkedin recruiter') else 'Hiring Manager'
    _phone = client_info.get('phone', '')
    _linkedin = client_info.get('linkedin', '')
    _rate = client_info.get('rate', 'Negotiable')
    _relocation_val = 'Open for relocation' if str(client_info.get('relocation', 'Yes')).lower() in ('yes', 'true', '1', 'open') else 'No relocation'

    plain_body = f"""Dear {_recruiter_display},

I came across your posting for a {target_role} position and am writing to express my strong interest. The role aligns closely with my background, and I would welcome the opportunity to be considered.

Please find my submission details below for your review:

--- SUBMISSION DETAILS ---
\u2022 Candidate Name: {candidate_name}
\u2022 Applied Role: {target_role}
\u2022 Total Experience: {client_info.get('experience', '4+ Years')}
\u2022 Phone / Contact: {_phone}
\u2022 Email Address: {candidate_email}
\u2022 Current Location: {client_info.get('location', 'Dallas, TX')}
\u2022 Relocation: {_relocation_val}
\u2022 Work Authorization: {client_info.get('work_auth', 'C2C')}
\u2022 Availability: {client_info.get('availability', 'Immediate')}
\u2022 Rate / Compensation: {_rate}
\u2022 LinkedIn Profile: {_linkedin}

I have attached my updated resume for your review. Are you available for a brief call sometime this week to discuss this position? Thank you for your time and consideration; I look forward to hearing from you.

Best regards,
{candidate_name}
Phone: {_phone} | Email: {candidate_email}
LinkedIn: {_linkedin}

-----------------------------------------
Referenced Job Description / Snippet:
{jd_summary}
{(chr(10) + 'Role Reference:') if _valid_post_url else ''}
{('- LinkedIn Post URL: ' + _valid_post_url) if _valid_post_url else ''}
-----------------------------------------
"""

    # --- HTML Email Body (styled to match the plain text structure) ---
    _jd_html_summary = jd_summary.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('\n', '<br>')
    _post_ref_html = (
        f'<br><strong>Role Reference:</strong><br>'
        f'LinkedIn Post URL: <a href="{_valid_post_url}" style="color:#2563EB;">{_valid_post_url}</a>'
        if _valid_post_url else ''
    )
    _linkedin_url = _linkedin if _linkedin else '#'

    html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; line-height: 1.65; color: #1a1a1a; max-width: 620px; margin: 0 auto; padding: 24px; }}
    p {{ margin: 0 0 12px; }}
    .greeting {{ font-size: 14px; margin-bottom: 14px; }}
    .submission-block {{ background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 6px; padding: 16px 20px; margin: 18px 0; }}
    .submission-block h3 {{ margin: 0 0 12px; font-size: 13px; font-weight: 700; color: #374151; letter-spacing: 0.5px; text-transform: uppercase; border-bottom: 1px solid #e5e7eb; padding-bottom: 8px; }}
    .submission-block table {{ width: 100%; border-collapse: collapse; }}
    .submission-block td {{ padding: 5px 0; font-size: 13.5px; vertical-align: top; }}
    .submission-block td.bullet {{ width: 18px; color: #6b7280; font-size: 12px; padding-top: 6px; }}
    .submission-block td.field-label {{ font-weight: 600; color: #374151; width: 175px; }}
    .submission-block td.field-value {{ color: #111827; }}
    .cta {{ margin: 18px 0 6px; }}
    .signature {{ margin-top: 20px; padding-top: 14px; border-top: 1px solid #e5e7eb; font-size: 13px; color: #374151; }}
    .signature strong {{ display: block; margin-bottom: 4px; font-size: 14px; }}
    .jd-footer {{ margin-top: 28px; padding: 14px 16px; background: #f3f4f6; border-left: 3px solid #9ca3af; border-radius: 4px; font-size: 12.5px; color: #6b7280; }}
    .jd-footer strong {{ display: block; margin-bottom: 6px; color: #4b5563; }}
    a {{ color: #2563EB; text-decoration: none; }}
  </style>
</head>
<body>
  <p class="greeting">Dear {_recruiter_display},</p>

  <p>I came across your posting for a <strong>{target_role}</strong> position and am writing to express my strong interest. The role aligns closely with my background, and I would welcome the opportunity to be considered.</p>

  <p>Please find my submission details below for your review:</p>

  <div class="submission-block">
    <h3>&#x2014;&#x2014; Submission Details &#x2014;&#x2014;</h3>
    <table>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Candidate Name:</td><td class="field-value"><strong>{candidate_name}</strong></td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Applied Role:</td><td class="field-value">{target_role}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Total Experience:</td><td class="field-value">{client_info.get('experience', '4+ Years')}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Phone / Contact:</td><td class="field-value">{_phone}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Email Address:</td><td class="field-value"><a href="mailto:{candidate_email}">{candidate_email}</a></td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Current Location:</td><td class="field-value">{client_info.get('location', 'Dallas, TX')}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Relocation:</td><td class="field-value">{_relocation_val}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Work Authorization:</td><td class="field-value"><strong>{client_info.get('work_auth', 'C2C')}</strong></td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Availability:</td><td class="field-value" style="color:#15803d;font-weight:600;">{client_info.get('availability', 'Immediate')}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">Rate / Compensation:</td><td class="field-value">{_rate}</td></tr>
      <tr><td class="bullet">&#x2022;</td><td class="field-label">LinkedIn Profile:</td><td class="field-value"><a href="{_linkedin_url}">{_linkedin if _linkedin else 'View Profile'}</a></td></tr>
    </table>
  </div>

  <p class="cta">I have attached my updated resume for your review. Are you available for a brief call sometime this week to discuss this position? Thank you for your time and consideration; I look forward to hearing from you.</p>

  <div class="signature">
    <strong>{candidate_name}</strong>
    Phone: {_phone} &nbsp;|&nbsp; Email: <a href="mailto:{candidate_email}">{candidate_email}</a><br>
    LinkedIn: <a href="{_linkedin_url}">{_linkedin if _linkedin else 'View Profile'}</a>
  </div>

  <div class="jd-footer">
    <strong>Referenced Job Description / Snippet:</strong>
    {_jd_html_summary}
    {_post_ref_html}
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
