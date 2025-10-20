#!/usr/bin/env python3
"""
Daily news automation script for Windows

What it does:
1) Fetches news via NewsAPI based on customizable topics and sources.
2) Uses the article description as a short summary.
3) Sends a daily HTML email via Gmail SMTP.

Configuration options:
- Simple mode: set API_KEY, EMAIL_USER, EMAIL_PASS, EMAIL_TO directly.
- Secure mode: create a .env file and use environment variables.

Dependencies:
- requests
- python-dotenv
"""

import os
import smtplib
import requests
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

# ------------------------------------------
# Load environment variables (if .env exists)
# ------------------------------------------
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# ------------------------------------------
# User configuration
# ------------------------------------------
# Simple mode: fill values here, or leave blank to use .env variables.
API_KEY    = os.getenv("NEWSAPI_KEY",   "YOUR_NEWSAPI_KEY_HERE")
EMAIL_USER = os.getenv("EMAIL_USER",    "your_gmail@gmail.com")
EMAIL_PASS = os.getenv("EMAIL_PASS",    "your_16_char_app_password")  # Gmail App Password (no spaces)
EMAIL_TO   = os.getenv("EMAIL_TO",      "recipient@example.com")

# Number of articles per topic
ARTICLES_PER_TOPIC = int(os.getenv("ARTICLES_PER_TOPIC", "4"))

# Language filter
LANGUAGE = os.getenv("LANGUAGE", "en")

# Optional domain filter (comma separated list)
DOMAINS = os.getenv("DOMAINS", ",".join([
    "statnews.com",
    "endpts.com",
    "fiercebiotech.com",
    "nature.com",
    "sciencemag.org",
    "techcrunch.com",
    "medicalnewstoday.com",
    "nih.gov"
]))

# Customizable search topics
TOPICS = {
    "AI": "\"artificial intelligence\" OR \"generative AI\" OR \"machine learning\" OR \"deep learning\"",
    "AI Biotech": "\"AI in biotech\" OR \"AI drug discovery\" OR \"bioinformatics AI\" OR \"biotech machine learning\"",
    "Pharma Business": "(\"pharma\" OR \"pharmaceutical\") AND (\"funding\" OR \"merger\" OR \"acquisition\" OR \"clinical trial\")",
    "Drug Development": "\"drug development\" OR \"drug pipeline\" OR \"new drug\" OR \"FDA approval\" OR \"IND\" OR \"Phase 1\" OR \"Phase 2\" OR \"Phase 3\"",
    "Biology Research": "\"biology research\" OR \"molecular biology\" OR \"CRISPR\" OR \"genome editing\" OR \"protein science\""
}
# Example to add your own:
# TOPICS["Your Custom Topic"] = "\"keyword a\" OR \"keyword b\""

# ------------------------------------------
# Helper functions
# ------------------------------------------
def summarize(description: str, max_sentences: int = 2) -> str:
    """Return the first one or two sentences of the article description."""
    if not description:
        return ""
    text = description.strip()
    for delim in [". ", "! ", "? "]:
        if delim in text:
            parts = text.split(delim)
            snippet = ". ".join(parts[:max_sentences]).strip()
            if snippet and not snippet.endswith("."):
                snippet += "."
            return snippet
    return text

def fetch_articles(query: str, page_size: int):
    """Fetch articles from NewsAPI."""
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "language": LANGUAGE,
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": API_KEY,
    }
    if DOMAINS.strip():
        params["domains"] = DOMAINS

    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    data = response.json()
    if data.get("status") != "ok":
        raise ValueError(f"NewsAPI error: {data.get('message')}")
    return data.get("articles", [])

def build_html_digest(items):
    """Build the email body as an HTML unordered list."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    html = [f"<p>Daily AI and Bio News Digest for {escape(now)}:</p>", "<ul>"]
    for topic, title, url, summary in items:
        t = escape(topic or "")
        ttl = escape(title or "")
        sm = escape(summary or "")
        if url:
            html.append(f"<li><strong>{t}</strong>: <a href=\"{escape(url)}\">{ttl}</a>"
                        + (f"<br><em>{sm}</em>" if sm else "") + "</li>")
        else:
            html.append(f"<li><strong>{t}</strong>: {ttl}"
                        + (f"<br><em>{sm}</em>" if sm else "") + "</li>")
    html.append("</ul>")
    return "\n".join(html)

def send_email(html_body: str):
    """Send the email using Gmail SMTP."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    subject = f"Daily AI and Bio News Digest ({now})"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_USER
    msg["To"] = EMAIL_TO
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_USER, EMAIL_PASS)
        server.sendmail(EMAIL_USER, EMAIL_TO, msg.as_string())

# ------------------------------------------
# Main process
# ------------------------------------------
def main():
    digest = []
    for topic, query in TOPICS.items():
        try:
            articles = fetch_articles(query, ARTICLES_PER_TOPIC)
        except Exception as ex:
            print(f"[WARN] Could not fetch for topic '{topic}': {ex}")
            continue

        for a in articles:
            title = (a.get("title") or "").strip()
            url = (a.get("url") or "").strip()
            description = (a.get("description") or "").strip()
            summary = summarize(description)
            digest.append((topic, title, url, summary))

    if digest:
        html_body = build_html_digest(digest)
    else:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        html_body = f"<p>No results for {escape(now)}. Consider broadening keywords or removing domain filters.</p>"

    try:
        send_email(html_body)
        print("Email sent successfully.")
    except Exception as ex:
        print(f"[ERROR] Failed to send email: {ex}")

# ------------------------------------------
# Entry point
# ------------------------------------------
if __name__ == "__main__":
    main()
