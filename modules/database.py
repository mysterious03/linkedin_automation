"""
Flat CSV Database Management Module
Handles reading, saving, and header auto-migrations for recruiters.csv and email_sent_history.csv.
"""

import os
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional

RECRUITERS_CSV = "data/recruiters.csv"
HISTORY_CSV = "data/email_sent_history.csv"

RECRUITERS_HEADERS = [
    "recruiter_name", "recruiter_email", "role", "post_url", 
    "job_description", "email_sent_status", "timestamp"
]

HISTORY_HEADERS = [
    "recruiter_name", "recruiter_email", "role", "post_url", "candidate",
    "email_sent_status", "timestamp", "subject", "message_id", 
    "followup_count", "last_followup_at", "replied"
]

def ensure_data_directory():
    """Creates the data directory if it does not exist."""
    os.makedirs("data", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    os.makedirs("scratch", exist_ok=True)
    os.makedirs("clients", exist_ok=True)

def migrate_csv_headers(filepath: str, expected_headers: List[str]):
    """Checks and migrates CSV file headers to match the target schema without data loss."""
    ensure_data_directory()
    if not os.path.exists(filepath):
        df = pd.DataFrame(columns=expected_headers)
        df.to_csv(filepath, index=False)
        return
        
    try:
        df = pd.read_csv(filepath)
    except Exception:
        df = pd.DataFrame(columns=expected_headers)
        df.to_csv(filepath, index=False)
        return
        
    missing_cols = [col for col in expected_headers if col not in df.columns]
    if missing_cols:
        for col in missing_cols:
            if col in ["followup_count", "replied"]:
                df[col] = 0
            else:
                df[col] = ""
        # Reorder columns
        df = df.reindex(columns=expected_headers)
        df.to_csv(filepath, index=False)

def initialize_database():
    """Ensures database files exist and headers are aligned."""
    migrate_csv_headers(RECRUITERS_CSV, RECRUITERS_HEADERS)
    migrate_csv_headers(HISTORY_CSV, HISTORY_HEADERS)

def load_recruiters() -> pd.DataFrame:
    """Loads recruiters database into DataFrame."""
    initialize_database()
    return pd.read_csv(RECRUITERS_CSV)

def save_recruiters(df: pd.DataFrame):
    """Saves DataFrame back to recruiters.csv."""
    initialize_database()
    df.to_csv(RECRUITERS_CSV, index=False)

def add_recruiter(record: Dict[str, Any]) -> bool:
    """
    Adds a recruiter record to recruiters.csv if recruiter_email is not already present.
    Returns True if added, False if duplicate.
    """
    df = load_recruiters()
    email = record.get("recruiter_email", "").strip().lower()
    if not email:
        return False
        
    # De-duplicate by recruiter_email
    if not df.empty and email in df['recruiter_email'].astype(str).str.lower().values:
        return False
        
    row = {
        "recruiter_name": record.get("recruiter_name", "Hiring Team"),
        "recruiter_email": email,
        "role": record.get("role", "Java Developer"),
        "post_url": record.get("post_url", ""),
        "job_description": record.get("job_description", ""),
        "email_sent_status": record.get("email_sent_status", "pending"),
        "timestamp": record.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    save_recruiters(df)
    return True

def load_history() -> pd.DataFrame:
    """Loads outreach history database into DataFrame."""
    initialize_database()
    return pd.read_csv(HISTORY_CSV)

def save_history(df: pd.DataFrame):
    """Saves DataFrame back to email_sent_history.csv."""
    initialize_database()
    df.to_csv(HISTORY_CSV, index=False)

def add_history_record(record: Dict[str, Any]):
    """Records an outreach or follow-up event in email_sent_history.csv."""
    df = load_history()
    row = {
        "recruiter_name": record.get("recruiter_name", ""),
        "recruiter_email": record.get("recruiter_email", "").strip().lower(),
        "role": record.get("role", ""),
        "post_url": record.get("post_url", ""),
        "candidate": record.get("candidate", "Default Candidate"),
        "email_sent_status": record.get("email_sent_status", "sent"),
        "timestamp": record.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        "subject": record.get("subject", ""),
        "message_id": record.get("message_id", ""),
        "followup_count": record.get("followup_count", 0),
        "last_followup_at": record.get("last_followup_at", ""),
        "replied": record.get("replied", 0)
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    save_history(df)

def is_already_contacted(candidate_name: str, recruiter_email: str) -> bool:
    """Checks if a given candidate has already emailed a specific recruiter."""
    df = load_history()
    if df.empty:
        return False
    recruiter_email_clean = recruiter_email.strip().lower()
    match = df[
        (df['candidate'].astype(str).str.lower() == candidate_name.lower()) & 
        (df['recruiter_email'].astype(str).str.lower() == recruiter_email_clean)
    ]
    return not match.empty
