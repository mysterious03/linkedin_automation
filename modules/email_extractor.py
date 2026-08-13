"""
Email Extractor Module
Extracts recruiter email addresses from post text or mailto: links using strict regex.
"""

import re
from typing import List, Optional

EMAIL_REGEX = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

# Common false positives or invalid domain endings to filter out
INVALID_DOMAINS = {'example.com', 'domain.com', 'email.com', 'test.com', 'linkedin.com', 'sentry.io'}

def extract_emails(text: str) -> List[str]:
    """Extracts all valid email addresses found in the provided text."""
    if not text:
        return []
    
    # Check mailto: links first
    mailto_matches = re.findall(r'mailto:([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', text, re.IGNORECASE)
    regex_matches = EMAIL_REGEX.findall(text)
    
    combined = set(mailto_matches + regex_matches)
    valid_emails = []
    
    for email in combined:
        email_clean = email.strip().lower()
        domain = email_clean.split('@')[-1]
        if domain not in INVALID_DOMAINS and not email_clean.startswith('info@') and not email_clean.startswith('noreply@'):
            valid_emails.append(email_clean)
            
    return valid_emails

def extract_first_email(text: str) -> Optional[str]:
    """Extracts the first valid email address from text, or None if none found."""
    emails = extract_emails(text)
    return emails[0] if emails else None

def clean_job_description(text: str) -> str:
    """
    Cleans raw scraped LinkedIn post text by stripping out UI noise including:
    - Recruiter profile header (name, title, connection degree, timestamp)
    - LinkedIn UI actions (Follow, Connect, Like, Comment, Repost, Send)
    - '...more' / 'see less' / 'see more' button remnants
    - Standalone promo hashtag lines (e.g. #GrabTheOpportunity alone on a line)
    - Engagement reaction counts at the end (e.g. "47 reactions · 12 comments")
    Returns the clean, complete job description text only.
    """
    if not text or text == "nan":
        return ""

    # --- Step 1: Remove inline '...more', '… more', 'see less', 'show less' artifacts ---
    text = re.sub(r'\s*\.{2,}more\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*…\s*more\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bsee less\b', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bshow less\b', '', text, flags=re.IGNORECASE)

    lines = text.split('\n')
    cleaned_lines = []

    # Noise patterns — line must match the ENTIRE line (anchored ^ ... $)
    noise_patterns = [
        r'^\s*feed post\s*$',
        r'^\s*follow\s*$',
        r'^\s*connect\s*$',
        r'^\s*join\s*$',
        r'^\s*promoted\s*$',
        r'^\s*\d+[mhdw]\s*[•·]?\s*$',            # e.g. "12m •", "2h"
        r'^\s*[•·]?\s*(1st|2nd|3rd\+?)\s*$',     # e.g. "• 2nd"
        r'^\s*like\s*$',
        r'^\s*comment\s*$',
        r'^\s*repost\s*$',
        r'^\s*send\s*$',
        r'^\s*see more\s*$',
        r'^\s*see less\s*$',
        r'^\s*show more\s*$',
        r'^\s*show less\s*$',
        # Engagement footer lines: "47 reactions", "12 comments", "3 reposts", "47 reactions · 12 comments · 3 reposts"
        r'^\s*\d+\s*(reactions?|comments?|reposts?|likes?|shares?)\s*([·•]\s*\d+\s*(reactions?|comments?|reposts?|likes?|shares?)\s*)*$',
        # "View X comments" / "X comments on this post"
        r'^\s*(view\s+)?\d+\s*(comments?|reactions?|likes?)\s*(on\s+this\s+post)?\s*$',
        # Standalone reaction/engagement counts with emoji or bullet separators
        r'^\s*[\d,]+\s*[·•]?\s*(reactions?|comments?|reposts?|likes?|shares?)\s*$',
        # Pure standalone promo hashtag lines (only one or two hashtags, no other content)
        r'^\s*#[A-Za-z]+(\s+#[A-Za-z]+){0,2}\s*$',
    ]

    # Footer trigger lines — once we see any of these, stop collecting content
    footer_triggers = re.compile(
        r'^\s*(like\s*[·•]\s*comment|comment\s*[·•]\s*repost|'
        r'\d+\s*(reactions?|likes?|comments?|reposts?)\s*([·•]|$)|'
        r'(reactions?|likes?|comments?|reposts?)\s*[·•]|'
        r'activate to view|view all comments|load more comments|'
        r'view \d+ comments?|\d+ comments? on this|'
        r'be the first to|add a comment)',
        re.IGNORECASE
    )

    start_found = False

    for line in lines:
        stripped = line.strip()

        # Stop collecting once we hit the engagement footer
        if footer_triggers.search(stripped):
            break

        if not stripped:
            if start_found:
                cleaned_lines.append("")
            continue

        # Check against noise patterns
        is_noise = any(re.search(p, stripped, re.IGNORECASE) for p in noise_patterns)
        if is_noise:
            continue

        # Skip recruiter profile header lines BEFORE actual job content starts
        if not start_found:
            # Skip title/headline lines (e.g. "Talent Acquisition Specialist at TechniPros")
            if re.search(
                r'\b(Talent Acquisition|Recruiter|HR Manager|HR Executive|Staffing|'
                r'Account Manager|Lead Recruiter|Hiring Manager|Technical Recruiter|'
                r'Sourcing Specialist)\b',
                stripped, re.IGNORECASE
            ):
                continue
            # Skip short proper-name lines (e.g. "Sheik Peerbhi")
            if re.match(r'^[A-Z][a-zA-Z\.\'\-]+(?:\s+[A-Z][a-zA-Z\.\'\-]+)+$', stripped) and len(stripped) < 40:
                continue
            start_found = True

        cleaned_lines.append(stripped)

    # Collapse excess blank lines, strip trailing whitespace
    result_text = '\n'.join(cleaned_lines)
    result_text = re.sub(r'\n{3,}', '\n\n', result_text).strip()
    return result_text



