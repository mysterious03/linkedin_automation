"""
Analytics Engine & Dark-Themed HTML Dashboard Exporter
Calculates pipeline metrics and generates output/analytics_report.html.
"""

import os
import pandas as pd
from datetime import datetime
from typing import Dict, Any

from modules.database import load_recruiters, load_history

HTML_OUTPUT_PATH = "output/analytics_report.html"

def generate_analytics_data() -> Dict[str, Any]:
    """Calculates summary statistics from recruiters and history databases."""
    df_rec = load_recruiters()
    df_hist = load_history()
    
    total_scraped = len(df_rec) if not df_rec.empty else 0
    pending_outreach = len(df_rec[df_rec['email_sent_status'] == 'pending']) if not df_rec.empty else 0
    
    total_sent = len(df_hist[df_hist['email_sent_status'] == 'sent']) if not df_hist.empty else 0
    total_replied = len(df_hist[df_hist['replied'] == 1]) if not df_hist.empty else 0
    total_followups = df_hist['followup_count'].sum() if not df_hist.empty and 'followup_count' in df_hist.columns else 0
    
    reply_rate = round((total_replied / total_sent * 100), 1) if total_sent > 0 else 0.0
    
    candidate_summary = []
    if not df_hist.empty and 'candidate' in df_hist.columns:
        grouped = df_hist.groupby('candidate')
        for cand, group in grouped:
            c_sent = len(group[group['email_sent_status'] == 'sent'])
            c_replied = len(group[group['replied'] == 1])
            c_rate = round((c_replied / c_sent * 100), 1) if c_sent > 0 else 0.0
            candidate_summary.append({
                "candidate": cand,
                "sent": c_sent,
                "replied": c_replied,
                "reply_rate": c_rate
            })
            
    recent_records = []
    if not df_hist.empty:
        recent_df = df_hist.sort_values(by="timestamp", ascending=False).head(10)
        for _, row in recent_df.iterrows():
            recent_records.append({
                "recruiter_name": str(row.get("recruiter_name", "")),
                "recruiter_email": str(row.get("recruiter_email", "")),
                "role": str(row.get("role", "")),
                "candidate": str(row.get("candidate", "")),
                "timestamp": str(row.get("timestamp", "")),
                "replied": "Yes" if int(row.get("replied", 0)) == 1 else "Pending"
            })

    return {
        "total_scraped": total_scraped,
        "pending_outreach": pending_outreach,
        "total_sent": total_sent,
        "total_replied": total_replied,
        "total_followups": total_followups,
        "reply_rate": reply_rate,
        "candidate_summary": candidate_summary,
        "recent_records": recent_records,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


def export_dark_html_dashboard() -> str:
    """Exports a sleek, dark-themed HTML dashboard to output/analytics_report.html."""
    data = generate_analytics_data()
    os.makedirs("output", exist_ok=True)
    
    cand_rows_html = ""
    for c in data["candidate_summary"]:
        cand_rows_html += f"""
        <tr>
            <td><strong>{c['candidate']}</strong></td>
            <td>{c['sent']}</td>
            <td>{c['replied']}</td>
            <td><span class="badge badge-success">{c['reply_rate']}%</span></td>
        </tr>
        """
        
    recent_rows_html = ""
    for r in data["recent_records"]:
        badge_cls = "badge-success" if r["replied"] == "Yes" else "badge-warning"
        recent_rows_html += f"""
        <tr>
            <td>{r['recruiter_name']}</td>
            <td><code>{r['recruiter_email']}</code></td>
            <td>{r['role']}</td>
            <td>{r['candidate']}</td>
            <td>{r['timestamp']}</td>
            <td><span class="badge {badge_cls}">{r['replied']}</span></td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Outreach Analytics & Performance Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --accent-blue: #38bdf8;
            --accent-green: #4ade80;
            --accent-purple: #c084fc;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --border-color: #334155;
        }}
        body {{
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-main);
            margin: 0;
            padding: 30px;
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            font-size: 24px;
            font-weight: 700;
            margin: 0;
            background: linear-gradient(90deg, #38bdf8, #c084fc);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        }}
        .card .title {{
            font-size: 13px;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .card .value {{
            font-size: 32px;
            font-weight: 700;
            margin-top: 10px;
            color: var(--text-main);
        }}
        .card.accent .value {{
            color: var(--accent-blue);
        }}
        .card.success .value {{
            color: var(--accent-green);
        }}
        .card.purple .value {{
            color: var(--accent-purple);
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 15px;
            color: var(--accent-blue);
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background-color: var(--card-bg);
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid var(--border-color);
            margin-bottom: 30px;
        }}
        th, td {{
            padding: 14px 18px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        th {{
            background-color: #0f172a;
            color: var(--text-muted);
            font-weight: 600;
            font-size: 13px;
        }}
        tr:last-child td {{
            border-bottom: none;
        }}
        code {{
            color: var(--accent-blue);
            background: rgba(56, 189, 248, 0.1);
            padding: 2px 6px;
            border-radius: 4px;
        }}
        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }}
        .badge-success {{
            background: rgba(74, 222, 128, 0.2);
            color: var(--accent-green);
        }}
        .badge-warning {{
            background: rgba(250, 204, 21, 0.2);
            color: #facc15;
        }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>Recruitment & Outreach Analytics</h1>
            <p style="color: var(--text-muted); margin: 5px 0 0 0; font-size: 13px;">C2C LinkedIn Scraping & Gmail Outreach System</p>
        </div>
        <div style="font-size: 12px; color: var(--text-muted);">
            Generated: {data['generated_at']}
        </div>
    </div>

    <div class="grid">
        <div class="card accent">
            <div class="title">Total Scraped</div>
            <div class="value">{data['total_scraped']}</div>
        </div>
        <div class="card">
            <div class="title">Pending Outreach</div>
            <div class="value">{data['pending_outreach']}</div>
        </div>
        <div class="card purple">
            <div class="title">Outreach Dispatched</div>
            <div class="value">{data['total_sent']}</div>
        </div>
        <div class="card success">
            <div class="title">Replies Detected</div>
            <div class="value">{data['total_replied']}</div>
        </div>
        <div class="card success">
            <div class="title">Response Rate</div>
            <div class="value">{data['reply_rate']}%</div>
        </div>
        <div class="card">
            <div class="title">Follow-ups Sent</div>
            <div class="value">{data['total_followups']}</div>
        </div>
    </div>

    <div class="section-title">Candidate Breakdown</div>
    <table>
        <thead>
            <tr>
                <th>Candidate Profile</th>
                <th>Emails Dispatched</th>
                <th>Replies Received</th>
                <th>Response Rate</th>
            </tr>
        </thead>
        <tbody>
            {cand_rows_html if cand_rows_html else '<tr><td colspan="4">No candidate history recorded yet.</td></tr>'}
        </tbody>
    </table>

    <div class="section-title">Recent Contacted Recruiters</div>
    <table>
        <thead>
            <tr>
                <th>Recruiter Name</th>
                <th>Email Address</th>
                <th>Target Role</th>
                <th>Candidate</th>
                <th>Sent Timestamp</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
            {recent_rows_html if recent_rows_html else '<tr><td colspan="6">No recent outreach records.</td></tr>'}
        </tbody>
    </table>
</body>
</html>
"""
    
    with open(HTML_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    print(f"✅ Dark-themed analytics dashboard exported to: {os.path.abspath(HTML_OUTPUT_PATH)}")
    return os.path.abspath(HTML_OUTPUT_PATH)
