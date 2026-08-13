"""
Filtering Module for USA Location, C2C Authorization, Bench Exclusion, and Domain Matching
"""

import re
from typing import List, Optional

NON_USA_INDICATORS = [
    "pune", "noida", "hyderabad", "bengaluru", "bangalore", "chennai", "mumbai",
    "delhi", "gurgaon", "gurugram", "karnataka", "tamil nadu", "india", "canada",
    "toronto", "vancouver", "uk", "london", "australia", "lahore", "karachi", "pakistan"
]

USA_LOCATION_INDICATORS = [
    "united states", "usa", "us remote", "c2c", "corp to corp", "corp-to-corp",
    "tx", "ca", "ny", "fl", "nc", "va", "il", "ga", "nj", "ma", "pa", "oh",
    "dallas", "austin", "houston", "san jose", "san francisco", "chicago",
    "new york", "atlanta", "charlotte", "seattle", "denver"
]

BENCH_EXCLUSION_PHRASES = [
    "on my bench", "candidate available", "marketing my consultant",
    "bench candidate", "available consultants", "our bench", "hotlist"
]

# --- C2C Filter ---
# Phrases that CONFIRM C2C is accepted
C2C_ALLOW_PHRASES = [
    r'\bc2c\b',
    r'corp\s*to\s*corp',
    r'corp-to-corp',
    r'\b1099\b',
    r'any\s+visa',
    r'all\s+visa',
    r'open\s+to\s+c2c',
    r'c2c\s*/\s*w2',
    r'w2\s*/\s*c2c',
    r'c2c\s+ok',
    r'c2c\s+accepted',
    r'both\s+c2c',
]

# Phrases that EXPLICITLY REJECT C2C
C2C_REJECT_PHRASES = [
    r'no\s+c2c',
    r'no\s+corp\s*to\s*corp',
    r'not\s+c2c',
    r'w2\s+only',
    r'w-2\s+only',
    r'only\s+w2',
    r'w2\s+candidates\s+only',
    r'must\s+be\s+on\s+w2',
    r'usc\s+only',
    r'us\s+citizens\s+only',
    r'gc\s+only',
    r'greencard\s+only',
    r'green\s+card\s+holders\s+only',
]


def is_c2c_post(text: str) -> bool:
    """
    Returns True if the post is compatible with C2C (Corp-to-Corp) candidates.
    - Returns False if any explicit C2C-rejection phrase is found.
    - Returns True if any C2C-allow phrase is present.
    - Defaults to True if unclear (no mention either way).
    """
    if not text:
        return False
    text_lower = text.lower()

    # Hard reject — explicitly says no C2C or W2 only
    for pattern in C2C_REJECT_PHRASES:
        if re.search(pattern, text_lower):
            return False

    # Explicit allow — mentions C2C / corp to corp / 1099 / any visa
    for pattern in C2C_ALLOW_PHRASES:
        if re.search(pattern, text_lower):
            return True

    # No mention either way — allow by default
    return True



def is_usa_job(text: str) -> bool:
    """
    Scans post text for location indicators.
    Returns False if any non-USA location indicator is found (unless explicitly negated).
    Returns True if USA indicators are present or default fallback applies.
    """
    if not text:
        return False
        
    text_lower = text.lower()
    
    # Reject non-USA locations
    for non_usa in NON_USA_INDICATORS:
        # Avoid false positives like "indiana" matching "india"
        pattern = r'\b' + re.escape(non_usa) + r'\b'
        if re.search(pattern, text_lower):
            # Check if it's explicitly stating "open to India/US" or just "offshore team in India"
            if "india" in non_usa and "indianapolis" in text_lower:
                continue
            return False
            
    # Check for USA indicators
    for usa_term in USA_LOCATION_INDICATORS:
        pattern = r'\b' + re.escape(usa_term) + r'\b'
        if re.search(pattern, text_lower):
            return True
            
    # Default to True if no non-USA indicators were found and general C2C context present
    return True

HIRING_INTENT_KEYWORDS = [
    "hiring", "looking for", "requirement", "open position", "job opening",
    "urgent requirement", "c2c", "w2", "contract", "role", "position",
    "need a", "immediate requirement", "active requirement", "remote role"
]

def matches_strict_filter(
    text: str,
    target_role: str = "Java Developer",
    exclusion_keywords: Optional[List[str]] = None,
    domain_mismatches: Optional[List[str]] = None
) -> bool:
    """
    Applies strict filtering criteria:
    1. Check for bench marketing / spam phrases.
    2. Check for C2C compatibility (reject W2-only posts).
    3. Check for USA location.
    4. Check for domain mismatches.
    5. Ensure post has actual hiring intent.
    Returns True if post passes all filters, False otherwise.
    """
    if not text:
        return False

    text_lower = text.lower()

    # 0. Job Hiring Intent Check
    has_hiring_intent = any(kw in text_lower for kw in HIRING_INTENT_KEYWORDS)
    if not has_hiring_intent:
        return False

    # 1. Bench mark phrases check
    phrases_to_check = BENCH_EXCLUSION_PHRASES + (exclusion_keywords or [])
    for phrase in phrases_to_check:
        if phrase.lower() in text_lower:
            return False

    # 2. C2C compatibility check — reject W2-only posts
    if not is_c2c_post(text):
        return False

    # 3. Location filter
    if not is_usa_job(text):
        return False

    # 4. Domain mismatch check
    mismatches = domain_mismatches or ["qa", "testing", "devops", "salesforce", "recruiter", "account manager"]
    target_role_lower = target_role.lower()

    for mismatch in mismatches:
        mismatch_lower = mismatch.lower()
        if mismatch_lower in target_role_lower:
            continue
        pattern = r'\b' + re.escape(mismatch_lower) + r'\b'
        if re.search(pattern, text_lower):
            lines = text_lower.split('\n')
            first_few_lines = " ".join(lines[:3])
            if re.search(pattern, first_few_lines):
                return False

    return True
