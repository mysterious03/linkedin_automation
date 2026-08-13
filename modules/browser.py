"""
Playwright Browser Wrapper
Manages Chromium instance and context storage state.
"""

import os
from playwright.sync_api import sync_playwright, BrowserContext, Page, Browser as PWBrowser

SESSION_FILE = "session/storage_state.json"

class Browser:
    def __init__(self, headless: bool = False, slow_mo: int = 200):
        os.makedirs("session", exist_ok=True)
        self.playwright = sync_playwright().start()
        
        self.browser: PWBrowser = self.playwright.chromium.launch(
            headless=headless,
            slow_mo=slow_mo,
            args=["--disable-blink-features=AutomationControlled", "--start-maximized"]
        )

        context_args = {
            "viewport": {"width": 1280, "height": 800},
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "permissions": ["clipboard-read", "clipboard-write"]
        }

        if os.path.exists(SESSION_FILE) and os.path.getsize(SESSION_FILE) > 10:
            context_args["storage_state"] = SESSION_FILE

        self.context: BrowserContext = self.browser.new_context(**context_args)
        self.page: Page = self.context.new_page()

    def save_session(self, path: str = SESSION_FILE):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.context.storage_state(path=path)
        print(f"✅ Session saved to {path}")

    def close(self):
        try:
            self.context.close()
            self.browser.close()
            self.playwright.stop()
        except Exception:
            pass