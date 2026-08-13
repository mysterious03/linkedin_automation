"""
LinkedIn Scraper Engine
Scrolls cards, expands post text, captures post URLs via 3-dots clipboard interceptor or permalinks,
extracts recruiter emails, filters non-US and bench posts, and saves to recruiters.csv.
"""

import time
import re
from typing import List, Dict, Any
from playwright.sync_api import Page
from modules.email_extractor import extract_first_email, clean_job_description
from modules.filters import matches_strict_filter
from modules.database import add_recruiter
from client_config import CANDIDATE_ROLES

def _build_linkedin_url_from_urn(urn: str) -> str:
    """
    Constructs a valid LinkedIn post permalink from a URN string.
    Handles activity:, ugcPost:, groupPost:, and share: URN types.
    """
    urn = urn.strip()
    # urn:li:activity:1234567  →  /feed/update/urn:li:activity:1234567/
    if "activity:" in urn:
        activity_id = urn.split("activity:")[-1].split(":")[0].strip()
        return f"https://www.linkedin.com/feed/update/urn:li:activity:{activity_id}/"
    # urn:li:ugcPost:1234567  →  /feed/update/urn:li:ugcPost:1234567/
    if "ugcPost:" in urn:
        ugc_id = urn.split("ugcPost:")[-1].split(":")[0].strip()
        return f"https://www.linkedin.com/feed/update/urn:li:ugcPost:{ugc_id}/"
    # urn:li:share:1234567  →  /feed/update/urn:li:share:1234567/
    if "share:" in urn:
        share_id = urn.split("share:")[-1].split(":")[0].strip()
        return f"https://www.linkedin.com/feed/update/urn:li:share:{share_id}/"
    # groupPost or unknown — use as-is appended to feed/update
    return f"https://www.linkedin.com/feed/update/{urn}/"


def extract_post_url(page: "Page", card_element) -> str:
    """
    Extracts the LinkedIn post permalink using a multi-stage strategy:
      1. data-urn / data-activity-urn DOM attribute (most reliable, no click needed)
      2. Href links within the card matching /posts/ or /feed/update/
      3. Clipboard via 3-dots menu (last resort — slow and sometimes blocked)
    Returns a clean URL string, or '' if all methods fail.
    """

    # --- Method 1: URN from card or child DOM attributes ---
    try:
        # Check the card element itself first
        urn = (
            card_element.get_attribute("data-urn")
            or card_element.get_attribute("data-activity-urn")
            or card_element.get_attribute("data-id")
        )
        if not urn:
            # Search inside card for elements with urn attributes
            urn_selectors = [
                "[data-urn*='activity']",
                "[data-urn*='ugcPost']",
                "[data-urn*='share']",
                "[data-activity-urn]",
                "[data-id*='activity']",
            ]
            for sel in urn_selectors:
                elems = card_element.locator(sel)
                if elems.count() > 0:
                    for n in range(min(elems.count(), 3)):
                        candidate = (
                            elems.nth(n).get_attribute("data-urn")
                            or elems.nth(n).get_attribute("data-activity-urn")
                            or elems.nth(n).get_attribute("data-id")
                            or ""
                        )
                        if candidate and any(k in candidate for k in ("activity:", "ugcPost:", "share:", "groupPost:")):
                            urn = candidate
                            break
                if urn:
                    break

        if urn and any(k in urn for k in ("activity:", "ugcPost:", "share:", "groupPost:")):
            url = _build_linkedin_url_from_urn(urn)
            return url
    except Exception:
        pass

    # --- Method 2: href links inside the card DOM ---
    try:
        link_patterns = [
            "a[href*='/feed/update/']",
            "a[href*='/posts/']",
            "a[href*='activity']",
            "a[href*='ugcPost']",
        ]
        for pattern in link_patterns:
            links = card_element.locator(pattern)
            if links.count() > 0:
                for n in range(min(links.count(), 5)):
                    href = links.nth(n).get_attribute("href") or ""
                    if href and ("/feed/update/" in href or "/posts/" in href):
                        if not href.startswith("http"):
                            href = "https://www.linkedin.com" + href
                        clean = href.split("?")[0].rstrip("/") + "/"
                        return clean
    except Exception:
        pass

    # --- Method 3: Clipboard via 3-dots menu (last resort) ---
    try:
        card_element.scroll_into_view_if_needed()
        time.sleep(0.3)

        # Try various 3-dots button selectors (LinkedIn changes these frequently)
        menu_selectors = [
            "button[aria-label*='control menu']",
            "button[aria-label*='More options']",
            "button[aria-label*='option']",
            ".feed-shared-control-menu__trigger",
            "button.artdeco-dropdown__trigger",
        ]
        clicked_menu = False
        for sel in menu_selectors:
            btn = card_element.locator(sel)
            if btn.count() > 0:
                try:
                    btn.first.click(timeout=1500)
                    time.sleep(0.5)
                    clicked_menu = True
                    break
                except Exception:
                    continue

        if clicked_menu:
            # Click "Copy link to post"
            copy_btn = page.locator("text=/Copy link to post|Copy link/i")
            if copy_btn.count() > 0:
                try:
                    page.evaluate("navigator.clipboard.writeText('')")
                    copy_btn.first.click(timeout=1500)
                    time.sleep(0.6)
                    copied = page.evaluate("navigator.clipboard.readText()")
                    if copied and "linkedin.com" in copied:
                        clean = copied.split("?")[0].rstrip("/") + "/"
                        return clean
                except Exception:
                    pass
            # Close the dropdown if copy failed
            try:
                page.keyboard.press("Escape")
                time.sleep(0.3)
            except Exception:
                pass
    except Exception:
        pass

    return ""

# Keep old name as alias for backward compatibility
def extract_post_url_via_clipboard(page, card_element) -> str:
    return extract_post_url(page, card_element)



def linkedin_scraper(page: Page, role: str = "Java Developer", role_key: str = "java_developer") -> List[Dict[str, Any]]:
    """
    Scrapes recruiter posts from the active LinkedIn search page.
    """
    role_config = CANDIDATE_ROLES.get(role_key, {})
    exclusion_keywords = role_config.get("exclusion_keywords", [])
    domain_mismatches = role_config.get("domain_mismatches", [])
    
    print("\n⏳ Scrolling search results and expanding post content...")
    
    # Scroll page 8 times, expanding ALL 'See more' buttons each pass
    for i in range(8):
        page.evaluate("window.scrollBy(0, 1000);")
        time.sleep(0.8)
        
        # Click ALL 'See more' / 'see more' buttons visible on page (no count limit)
        see_more_btns = page.locator(
            "button:has-text('see more'), button:has-text('See more'), "
            "button.feed-shared-inline-show-more-text__see-more-less-toggle, "
            "span.see-more"
        )
        count = see_more_btns.count()
        for idx in range(count):
            try:
                see_more_btns.nth(idx).click(timeout=1000)
                time.sleep(0.2)
            except Exception:
                pass

    time.sleep(2)
    
    # Locate post card containers (expanded selectors for feed updates, search cards, and embedded posts)
    card_selectors = [
        ".feed-shared-update-v2",
        "[data-urn*='activity']",
        "li.reusable-search__result-container",
        ".reusable-search__result-container",
        "div.search-results-container li",
        ".entity-result",
        "[role='listitem']",
        "article",
        "div.occludable-update"
    ]
    
    cards = None
    for sel in card_selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            cards = loc
            break
            
    if not cards or cards.count() == 0:
        print("⚠️ No post cards detected on page.")
        return []
        
    card_count = cards.count()
    print(f"📌 Found {card_count} feed cards. Processing details & emails...")
    
    scraped_recruiters = []
    
    for i in range(card_count):
        card = cards.nth(i)
        try:
            # Scroll this card into view and expand any 'See more' buttons inside it
            try:
                card.scroll_into_view_if_needed()
                time.sleep(0.3)
                card_see_more = card.locator(
                    "button:has-text('see more'), button:has-text('See more'), "
                    "button.feed-shared-inline-show-more-text__see-more-less-toggle, "
                    "span.see-more"
                )
                for sm_idx in range(card_see_more.count()):
                    try:
                        card_see_more.nth(sm_idx).click(timeout=1500)
                        time.sleep(0.3)
                    except Exception:
                        pass
            except Exception:
                pass

            # Extract full post text content (after expansion)
            text_content = card.inner_text()
            if not text_content:
                continue
                
            # Extract email
            email = extract_first_email(text_content)
            if not email:
                continue
                
            # Apply strict filters (C2C compatibility, USA location, bench marketing, domain mismatch)
            if not matches_strict_filter(text_content, role, exclusion_keywords, domain_mismatches):
                # Identify reason for clearer logging
                from modules.filters import is_c2c_post, is_usa_job
                if not is_c2c_post(text_content):
                    print(f"⛔ Excluded '{email}' — W2 Only / No C2C post.")
                elif not is_usa_job(text_content):
                    print(f"⏩ Excluded '{email}' — Non-USA location.")
                else:
                    print(f"⏩ Excluded '{email}' — Bench/domain mismatch filter.")
                continue
                
            # Extract recruiter name
            recruiter_name = "LinkedIn Recruiter"

            def _clean_actor_name(raw: str) -> str:
                """Strips LinkedIn degree/bullet/timestamp suffix from a name string."""
                # Take only the first line
                raw = raw.split('\n')[0].strip()
                # Remove degree suffix like '• 2nd', '• 3rd+', ' 1st'
                raw = re.sub(r'\s*[•·]\s*(1st|2nd|3rd\+?|\d+).*$', '', raw).strip()
                # Remove trailing timestamp like '12m', '2h', '3d'
                raw = re.sub(r'\s*\b\d+[mhdw]\b.*$', '', raw).strip()
                # Remove trailing comma-separated titles like ", Recruiter at TechniPros"
                raw = re.sub(r'\s*,.*$', '', raw).strip()
                return raw

            # Selector 1: LinkedIn DOM actor element selectors (most reliable)
            actor_selectors = [
                # Current LinkedIn feed card name selectors
                ".update-components-actor__name span[aria-hidden='true']",
                ".update-components-actor__name span:not([class])",
                ".update-components-actor__name",
                # Older LinkedIn feed
                ".feed-shared-actor__name span[aria-hidden='true']",
                ".feed-shared-actor__name",
                # Search result cards
                ".entity-result__title-text a span[aria-hidden='true']",
                ".entity-result__title-text span[aria-hidden='true']",
                # Accessibility-tagged name spans LinkedIn uses
                "[data-anonymize='person-name']",
                "span[aria-hidden='true'].visually-hidden + span",
                # Actor meta info block
                ".update-components-actor__meta span[aria-hidden='true']",
            ]

            for sel in actor_selectors:
                try:
                    elem = card.locator(sel)
                    if elem.count() > 0:
                        raw_name = elem.first.inner_text().strip()
                        if raw_name:
                            cleaned_name = _clean_actor_name(raw_name)
                            _generic = {
                                "feed post", "join", "follow", "connect", "promoted",
                                "see more", "like", "comment", "repost", "send",
                                "linkedin", "linkedin member", "linkedin recruiter"
                            }
                            if (cleaned_name
                                    and len(cleaned_name) >= 2
                                    and len(cleaned_name) < 55
                                    and cleaned_name.lower() not in _generic
                                    and not cleaned_name[0].isdigit()
                                    and not cleaned_name.lower().startswith("http")
                                    and '@' not in cleaned_name):
                                recruiter_name = cleaned_name
                                break
                except Exception:
                    continue

            # Selector 2: Parse from post header text lines
            if recruiter_name == "LinkedIn Recruiter" and text_content:
                lines = [line.strip() for line in text_content.split('\n') if line.strip()]
                _skip_words = {
                    "feed post", "join", "follow", "connect", "promoted",
                    "like", "comment", "repost", "send", "see more"
                }
                for line in lines[:15]:
                    if line.lower() in _skip_words:
                        continue
                    cleaned = _clean_actor_name(line)
                    # Accept: "First Last", "First M. Last", or even a single proper name
                    # Minimum: starts with uppercase, 3+ chars, no email/url chars
                    if (cleaned
                            and re.match(r'^[A-Z][a-zA-Z\.\'\ \-]{2,}', cleaned)
                            and 3 <= len(cleaned) <= 50
                            and '@' not in cleaned
                            and 'http' not in cleaned.lower()
                            and not any(c.isdigit() for c in cleaned[:3])):
                        recruiter_name = cleaned
                        break

            # Selector 3: Extract name from LinkedIn profile link slug
            if recruiter_name == "LinkedIn Recruiter":
                try:
                    profile_links = card.locator("a[href*='/in/']")
                    if profile_links.count() > 0:
                        href = profile_links.first.get_attribute("href") or ""
                        match = re.search(r'/in/([^/?]+)', href)
                        if match:
                            slug = match.group(1)
                            # Remove trailing alphanumeric hash (e.g. -a071a728)
                            slug = re.sub(r'-[a-f0-9]{6,}$', '', slug)
                            name_parts = [
                                p.capitalize() for p in slug.split('-')
                                if p.isalpha() and len(p) >= 2
                            ]
                            if 1 <= len(name_parts) <= 5:
                                recruiter_name = " ".join(name_parts)
                except Exception:
                    pass

            # Selector 4: Last resort — derive first name from recruiter email local-part
            if recruiter_name == "LinkedIn Recruiter":
                try:
                    local = email.split('@')[0]  # e.g. sheik.peerbhi or john_doe or jdoe123
                    # Split on . _ - and take the first part
                    first_part = re.split(r'[._\-]', local)[0]
                    # Strip numbers
                    first_part = re.sub(r'\d+', '', first_part).strip()
                    if len(first_part) >= 2:
                        recruiter_name = first_part.capitalize()
                except Exception:
                    pass
                    
            # Extract post URL using multi-stage strategy (URN → href → clipboard)
            post_url = extract_post_url(page, card)
            if not post_url or "search/results" in post_url:
                post_url = ""
                print(f"   ⚠️  Could not resolve post URL for {email}")
            else:
                print(f"   🔗 Post URL found: {post_url}")

                
            cleaned_text = clean_job_description(text_content)
            recruiter_data = {
                "recruiter_name": recruiter_name,
                "recruiter_email": email,
                "role": role,
                "post_url": post_url,
                "job_description": (cleaned_text if cleaned_text else text_content)[:4000], # store full clean job description
                "email_sent_status": "pending"
            }
            
            added = add_recruiter(recruiter_data)
            if added:
                print(f"✨ Successfully scraped: {recruiter_name} ({email})")
                scraped_recruiters.append(recruiter_data)
            else:
                print(f"ℹ️ Skipped duplicate email: {email}")
                
        except Exception as e:
            print(f"⚠️ Error parsing card #{i+1}: {e}")
            continue
            
    print(f"\n✅ Total new recruiters saved: {len(scraped_recruiters)}")
    return scraped_recruiters