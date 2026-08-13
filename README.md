# 🚀 LinkedIn & Gmail Recruitment Outreach Automation System

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)
![Gmail](https://img.shields.io/badge/Gmail-SMTP%20%2F%20IMAP-EA4335?style=for-the-badge&logo=gmail&logoColor=white)
![AI Powered](https://img.shields.io/badge/AI-Gemini%20%7C%20Groq%20%7C%20OpenRouter-FF6B35?style=for-the-badge&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**An end-to-end AI-powered job outreach pipeline — scrapes LinkedIn recruiters, generates personalized emails & tailored resumes with AI, sends via Gmail, detects replies, auto-follows up, and renders a live analytics dashboard.**

[Features](#-features) • [Architecture](#-architecture) • [Project Structure](#-project-structure) • [Setup](#%EF%B8%8F-setup--installation) • [Usage](#-usage) • [Tech Stack](#-tech-stack)

</div>

---

## 🎯 What Does This Do?

Instead of spending hours manually searching LinkedIn, copying recruiter emails, crafting individual messages, and tracking follow-ups — this system automates the **entire job outreach workflow** for you:

| Without Automation | With This System |
|---|---|
| 🕐 3-4 hours/day manual LinkedIn browsing | ⚡ Fully automated background scraping |
| ✍️ Writing emails one by one | 🤖 AI-personalized emails per recruiter |
| 📎 Manually attaching resumes | 📄 Auto-tailored resumes for each role |
| 🗂️ Spreadsheet tracking | 📊 Live dark-mode analytics dashboard |
| 😓 Forgetting to follow up | 🔁 Automatic threaded follow-ups after 7 days |
| 📧 Manual inbox monitoring | 📬 IMAP reply detection & status tracking |

---

## ✨ Features

- 🕷️ **LinkedIn Scraper** — Playwright-powered bot searches posts, extracts recruiter emails and job descriptions with multi-stage URL extraction (URN → DOM → clipboard fallback)
- 🤖 **AI Email Writer** — Uses Gemini / Groq / OpenRouter to craft unique, context-aware cold outreach emails tailored to each recruiter's job post
- 📄 **Resume Customizer** — Dynamically generates tailored `.docx` resumes using `python-docx` based on the target role and job description
- 📧 **Gmail Outreach Engine** — Sends batched emails via SMTP with safety delays, duplicate guards, and configurable batch limits
- 🔁 **Threaded Follow-ups** — Detects un-replied contacts and sends polite follow-up emails in the **same Gmail thread** after a configurable threshold (default 7 days)
- 📬 **IMAP Reply Detector** — Syncs your Gmail inbox to track which recruiters have responded and marks them accordingly
- 📊 **Dark-Mode Analytics Dashboard** — Exports a beautiful interactive HTML dashboard showing sent/replied/pending stats
- ⚡ **One-Click Auto Pipeline** — Single command runs the entire workflow end-to-end: login check → reply sync → scrape → send → follow-up → dashboard
- 🔐 **Secure Credential Management** — All secrets stored in `.env`, never hardcoded; session cookies saved locally
- 🛡️ **Smart Spam Protection** — Random email delays, batch size caps, duplicate recruiter detection, and role-based filtering

---

## 🏗️ Architecture

```
LinkedIn Feed
     ↓
[linkedin_search.py] ──→ [linkedin_scraper.py] ──→ [database.py / recruiters.csv]
                                                           ↓
                                                    [gmail_sender.py]
                                                    (AI email + SMTP)
                                                           ↓
                                                  [followup_sender.py]
                                                  (IMAP + thread reply)
                                                           ↓
                                                   [analytics.py]
                                                 (HTML Dashboard)
```

### Full Pipeline Flow

```
auto_pipeline.py
  │
  ├── 1. ensure_linkedin_session()     → login_check / headful login
  ├── 2. check_replies()               → IMAP inbox sync
  ├── 3. linkedin_search()             → LinkedIn feed keyword search
  ├── 4. linkedin_scraper()            → Extract recruiters → recruiters.csv
  ├── 5. send_gmail_outreach()         → AI email gen → Gmail SMTP send
  ├── 6. send_threaded_followups()     → 7-day follow-up in same thread
  └── 7. export_dark_html_dashboard()  → Render analytics HTML page
```

---

## 📁 Project Structure

```
linkedin_automation/
│
├── 📄 main.py                    ← Interactive CLI menu (8 options)
├── ⚡ auto_pipeline.py           ← One-click fully automated pipeline
├── 🔑 client_config.py           ← Candidate profiles & target role configs
│
├── 📧 gmail_sender.py            ← AI email writer + Gmail SMTP sender
├── 🔁 followup_sender.py         ← Threaded follow-up email dispatcher
├── 📬 imap_reply_detector.py     ← Gmail IMAP inbox reply detector
├── 📊 analytics.py               ← Dark-mode analytics HTML dashboard
├── 📄 resume_customizer.py       ← AI-powered resume tailoring engine
├── 🔒 lock_util.py               ← Process lock guard (prevents duplicates)
│
├── modules/
│   ├── __init__.py
│   ├── 🌐 browser.py             ← Playwright Chromium browser manager
│   ├── 💾 database.py            ← CSV database schema & CRUD operations
│   ├── 🔑 linkedin_login.py      ← LinkedIn session login & cookie storage
│   ├── 🔍 linkedin_search.py     ← LinkedIn feed search navigation
│   ├── 🕷️ linkedin_scraper.py    ← Core scraper: posts → emails → DB
│   ├── 🎯 filters.py             ← Recruiter post filtering rules
│   └── 📧 email_extractor.py     ← Email regex extractor from post text
│
├── data/                         ← Auto-generated CSV databases (gitignored)
│   ├── recruiters.csv
│   └── email_history.csv
│
├── clients/
│   └── default_resume.docx       ← Base resume template
│
├── output/                       ← Generated dashboards & resumes (gitignored)
│
├── session/                      ← LinkedIn browser cookies (gitignored)
│
├── 🔐 .env                       ← Secrets & API keys (gitignored)
├── 📋 requirements.txt           ← Python dependencies
└── 🖥️ run_auto.bat              ← Windows one-click launcher
```

---

## ⚙️ Setup & Installation

### Prerequisites

- Python **3.10+**
- A **Gmail account** with [App Password enabled](https://support.google.com/accounts/answer/185833)
- A **LinkedIn account**
- At least one AI API key: [Google Gemini](https://aistudio.google.com/), [Groq](https://console.groq.com/), or [OpenRouter](https://openrouter.ai/)

---

### Step 1 — Clone the Repository

```bash
git clone https://github.com/mysterious03/linkedin_automation.git
cd linkedin_automation
```

### Step 2 — Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Install Playwright Browser

```bash
playwright install chromium
```

### Step 5 — Configure `.env` File

Create a `.env` file in the project root:

```env
# Gmail Credentials
GMAIL_EMAIL=your.email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx

# AI API Keys (use at least one)
GEMINI_API_KEY=your_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here

# LinkedIn Credentials (for initial session login)
LINKEDIN_EMAIL=your.linkedin@email.com
LINKEDIN_PASSWORD=your_linkedin_password
```

> **Security Note:** The `.env` file is listed in `.gitignore` and will **never** be committed to the repository.

### Step 6 — Configure Candidate Profile

Edit `client_config.py` to add your candidate information and target roles:

```python
CLIENTS = {
    "candidate_1": {
        "name": "Your Name",
        "phone": "+1-XXX-XXX-XXXX",
        "email": "your.email@gmail.com",
        "primary_role_key": "java_developer",
        "resume_path": "clients/your_resume.docx"
    }
}
```

---

## 🚀 Usage

### Option A — Interactive CLI Menu

```bash
python main.py
```

| Option | Action |
|--------|--------|
| `1` | ✅ Validate system setup & environment |
| `2` | 🔑 Login / refresh LinkedIn session |
| `3` | 🕷️ Scrape LinkedIn recruiters only |
| `4` | 📧 Send outreach emails only |
| `5` | ⚡ One-click: Scrape + Send |
| `6` | 🔁 Send follow-up emails |
| `7` | 📊 Generate analytics dashboard |
| `8` | 📬 Sync IMAP inbox replies |
| `0` | 🚪 Exit |

---

### Option B — Automated One-Click Pipeline

```bash
python auto_pipeline.py
```

**Available flags:**

```bash
# Test/simulation mode (no real emails sent)
python auto_pipeline.py --test

# Visible browser window
python auto_pipeline.py --headful

# Override target role
python auto_pipeline.py --role java_developer
python auto_pipeline.py --role python_developer
python auto_pipeline.py --role fullstack_developer
python auto_pipeline.py --role data_engineer
python auto_pipeline.py --role devops_engineer
python auto_pipeline.py --role react_developer

# Set max emails per batch
python auto_pipeline.py --limit 10

# Combine flags
python auto_pipeline.py --headful --test --role react_developer --limit 3
```

### Option C — Windows Launcher

Double-click `run_auto.bat` or run:

```bat
run_auto.bat
```

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| **Python 3.10+** | Core application language |
| **Playwright** | Automated Chromium browser for LinkedIn scraping |
| **Pandas** | CSV database management & recruiter data processing |
| **Google Gemini / Groq / OpenRouter** | AI email generation & resume tailoring |
| **python-docx** | Dynamic `.docx` resume generation & editing |
| **PyPDF** | PDF resume reading & parsing |
| **smtplib (SMTP)** | Gmail outreach email sending |
| **imaplib (IMAP)** | Gmail inbox reply detection |
| **python-dotenv** | Secure `.env` credential loading |
| **BeautifulSoup4** | HTML post text parsing |
| **HTML / CSS / JS** | Dark-mode analytics dashboard rendering |

---

## 🛡️ Safety & Compliance

| Feature | Description |
|---|---|
| **Random Send Delays** | 30–90 second pauses between emails |
| **Batch Size Cap** | Configurable limit (default: 5) per run |
| **Duplicate Guard** | Skips already-contacted recruiters |
| **Session Persistence** | Stores LinkedIn cookies locally |
| **Role Filtering** | Filters irrelevant posts (QA, bench, off-shore only) |
| **US-Only Filter** | Targets US-based C2C/W2 opportunities only |
| **Process Lock** | Prevents multiple pipeline instances |

> ⚠️ **Disclaimer:** Use responsibly and in compliance with [LinkedIn's Terms of Service](https://www.linkedin.com/legal/user-agreement) and [Gmail's Acceptable Use Policy](https://support.google.com/mail/answer/8151). Automated scraping may violate LinkedIn ToS. Use at your own risk.

---

## 🔧 Troubleshooting

| Problem | Solution |
|---|---|
| `LinkedIn session expired` | Run `python main.py` → Option `2` to re-login |
| `Gmail auth failed` | Verify Gmail App Password in `.env`; ensure 2FA is ON |
| `No emails extracted` | Some posts hide emails; multiple fallback strategies are used |
| `Playwright browser error` | Run `playwright install chromium` again |
| `AI API error` | Check API key validity; system auto-falls back to next available AI |
| `Permission denied on session/` | Ensure the `session/` directory is writable |

---

## 📌 Roadmap

- [ ] 🌐 Web UI dashboard for real-time monitoring
- [ ] 📅 Scheduled cron job integration
- [ ] 💼 LinkedIn direct message (DM) outreach module
- [ ] 🔔 Email/SMS notification on recruiter reply
- [ ] 🧪 Unit test coverage for all modules
- [ ] 📦 Docker container for cross-platform deployment

---

## 📄 License

This project is licensed under the **MIT License**.

---

<div align="center">

Built with ❤️ to automate the tedious parts of job hunting.

**⭐ Star this repo if it helped you land interviews!**

</div>
