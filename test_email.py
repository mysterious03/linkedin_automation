"""
Diagnostic Script: Test Gmail SMTP Connection in VS Code
Run this file directly in VS Code (F5 or Run Python File) to verify email setup.
"""

import os
import sys
import socket
import ssl
import smtplib
from dotenv import load_dotenv

# Force UTF-8 stdout if needed
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Ensure .env is loaded from workspace root
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=env_path)

GMAIL_EMAIL = os.getenv("GMAIL_EMAIL") or os.getenv("EMAIL")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD") or os.getenv("PASSWORD")

if GMAIL_APP_PASSWORD:
    GMAIL_APP_PASSWORD = GMAIL_APP_PASSWORD.replace(" ", "").strip()

print("=" * 60)
print("[+] VS CODE GMAIL SMTP DIAGNOSTIC TEST")
print("=" * 60)
print(f"Python Executable : {sys.executable}")
print(f"Loaded Gmail Email: {GMAIL_EMAIL or 'NOT SET IN .env'}")
print(f"App Password status: {'Loaded (' + str(len(GMAIL_APP_PASSWORD or '')) + ' chars)' if GMAIL_APP_PASSWORD else 'NOT SET IN .env'}")
print("-" * 60)

if not GMAIL_EMAIL or not GMAIL_APP_PASSWORD:
    print("[-] Error: GMAIL_EMAIL or GMAIL_APP_PASSWORD is missing in .env file.")
    sys.exit(1)

success = False
errors = []

# Method 1: Standard STARTTLS Port 587
print("[>] Attempting Method 1: Standard STARTTLS (Port 587)...")
try:
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
        print("[SUCCESS] Connected & Authenticated via Method 1 (Standard 587).")
        success = True
except Exception as e:
    print(f"  └─ Method 1 failed: {e}")
    errors.append(f"Method 1 (Std 587): {e}")

# Method 2: Standard SSL Port 465
if not success:
    print("\n[>] Attempting Method 2: Standard SSL (Port 465)...")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.ehlo()
            server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
            print("[SUCCESS] Connected & Authenticated via Method 2 (Standard 465).")
            success = True
    except Exception as e:
        print(f"  └─ Method 2 failed: {e}")
        errors.append(f"Method 2 (Std 465): {e}")

# Method 3: Forced IPv4 STARTTLS Port 587
if not success:
    print("\n[>] Attempting Method 3: Forced IPv4 STARTTLS (Port 587)...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(15)
        sock.connect(("smtp.gmail.com", 587))
        server = smtplib.SMTP()
        server._host = "smtp.gmail.com"
        server.sock = sock
        server.file = sock.makefile('rb')
        server.getreply()
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
        print("[SUCCESS] Connected & Authenticated via Method 3 (Forced IPv4 587).")
        success = True
        server.quit()
    except Exception as e:
        print(f"  └─ Method 3 failed: {e}")
        errors.append(f"Method 3 (IPv4 587): {e}")

# Method 4: Forced IPv4 SSL Port 465
if not success:
    print("\n[>] Attempting Method 4: Forced IPv4 SSL (Port 465)...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(15)
        sock.connect(("smtp.gmail.com", 465))
        ctx = ssl.create_default_context()
        ssl_sock = ctx.wrap_socket(sock, server_hostname="smtp.gmail.com")
        server = smtplib.SMTP_SSL()
        server._host = "smtp.gmail.com"
        server.sock = ssl_sock
        server.file = ssl_sock.makefile('rb')
        server.getreply()
        server.ehlo()
        server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
        print("[SUCCESS] Connected & Authenticated via Method 4 (Forced IPv4 465).")
        success = True
        server.quit()
    except Exception as e:
        print(f"  └─ Method 4 failed: {e}")
        errors.append(f"Method 4 (IPv4 465): {e}")

print("=" * 60)
if success:
    print("SUCCESS: SMTP Email Sending is WORKING in VS Code!")
else:
    print("FAILED: ALL SMTP METHODS FAILED in VS Code:")
    for err in errors:
        print(f"   • {err}")
    print("\nTroubleshooting Tips:")
    print("   1. Check if Antivirus (Avast/AVG/McAfee/Kaspersky) Mail Shield is active.")
    print("   2. Try switching Wi-Fi network or using a Mobile Hotspot.")
    print("   3. Verify 2-Step Verification & App Password on your Google Account.")
print("=" * 60)
