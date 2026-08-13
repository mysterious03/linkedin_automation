"""
LinkedIn Search Query Constructor & Navigation Module
Constructs target C2C queries with geo-targeting and past 24h/1w filters.
"""

import time
from urllib.parse import quote
from playwright.sync_api import Page
from modules.linkedin_login import linkedin_login

def build_search_query(role: str) -> str:
    """Builds structured C2C search query for recruiter outreach."""
    return f'"{role}" C2C -hotlist -fulltime -"available consultants" -Bench'

def linkedin_search(page: Page, role: str = "Java Developer") -> str:
    """
    Constructs search URL and navigates to LinkedIn content posts search results.
    Targeted to USA (geoUrn=103644278) and past 24 hours.
    """
    query = build_search_query(role)
    encoded_query = quote(query)
    
    # Primary URL: targeting USA past 24h
    search_url = (
        f"https://www.linkedin.com/search/results/content/?"
        f"datePosted=%22past-24h%22&"
        f"geoUrn=%5B%22103644278%22%5D&"
        f"keywords={encoded_query}&"
        f"origin=FACETED_SEARCH&"
        f"sortBy=%22date_posted%22"
    )
    
    print(f"\n🔍 Searching LinkedIn Content for role '{role}'...")
    print(f"Query URL: {search_url}")
    
    page.goto(search_url, wait_until="domcontentloaded")
    time.sleep(3)
    
    # Check if redirected to login / authwall
    if "login" in page.url or "signup" in page.url or "authwall" in page.url or "checkpoint" in page.url:
        print("⚠️ Redirected to login page during search. Initiating automatic login...")
        email_field = page.locator("input#username, input[type='email']")
        if email_field.count() > 0:
            import os
            email = os.getenv("LINKEDIN_EMAIL") or os.getenv("EMAIL")
            password = os.getenv("LINKEDIN_PASSWORD") or os.getenv("PASSWORD")
            if email and password:
                page.locator("input#username, input[type='email']").first.fill(email)
                page.locator("input#password, input[type='password']").first.fill(password)
                page.locator("button[type='submit']").first.click()
                time.sleep(5)
                page.goto(search_url, wait_until="domcontentloaded")
                time.sleep(3)
                
    return search_url