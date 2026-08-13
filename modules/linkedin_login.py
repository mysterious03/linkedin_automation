"""
LinkedIn Authentication Module
Handles headful login, 2FA/CAPTCHA wait, and session storage.
"""

import os
import time
from dotenv import load_dotenv
from modules.browser import Browser, SESSION_FILE

load_dotenv()

EMAIL = os.getenv("LINKEDIN_EMAIL") or os.getenv("EMAIL")
PASSWORD = os.getenv("LINKEDIN_PASSWORD") or os.getenv("PASSWORD")

def linkedin_login(browser: Browser = None) -> bool:
    """
    Automates headful browser login to establish cookies and save session state.
    """
    close_when_done = False
    if browser is None:
        browser = Browser(headless=False)
        close_when_done = True
        
    page = browser.page
    print("\n🔑 Navigating to LinkedIn Login page...")
    
    try:
        page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
        
        # Check if already logged in or redirected to feed
        if "feed" in page.url or page.locator(".global-nav").count() > 0:
            print("✅ Already logged in to LinkedIn!")
            browser.save_session(SESSION_FILE)
            if close_when_done:
                browser.close()
            return True
            
        if EMAIL and PASSWORD:
            email_field = page.locator("input#username, input[type='email']")
            pass_field = page.locator("input#password, input[type='password']")
            
            if email_field.count() > 0 and pass_field.count() > 0:
                email_field.first.fill(EMAIL)
                pass_field.first.fill(PASSWORD)
                submit_btn = page.locator("button[type='submit']")
                if submit_btn.count() > 0:
                    submit_btn.first.click()
                    print("--> Credentials submitted. Waiting for login verification...")

        print("\n[Notice] If CAPTCHA or 2FA code is requested, please complete it in the opened browser window.")
        
        # Wait up to 120 seconds for global navigation bar indicating feed load
        try:
            page.wait_for_selector(".global-nav, [data-control-name='nav.settings']", timeout=120000)
            print("✅ Login Successful! Feed loaded.")
            browser.save_session(SESSION_FILE)
            if close_when_done:
                browser.close()
            return True
        except Exception:
            if "feed" in page.url:
                print("✅ Logged in (feed URL detected).")
                browser.save_session(SESSION_FILE)
                if close_when_done:
                    browser.close()
                return True
            else:
                print("❌ Login timed out or did not reach feed.")
                if close_when_done:
                    browser.close()
                return False
                
    except Exception as e:
        print(f"❌ LinkedIn Login Error: {e}")
        if close_when_done:
            browser.close()
        return False