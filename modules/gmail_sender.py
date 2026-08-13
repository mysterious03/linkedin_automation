"""
Gmail Sender Module Wrapper
Re-exports gmail_sender implementation for package compatibility.
"""

from gmail_sender import (
    send_gmail_outreach,
    extract_jd_tech_hooks,
    JD_KEYWORDS
)

__all__ = ["send_gmail_outreach", "extract_jd_tech_hooks", "JD_KEYWORDS"]
