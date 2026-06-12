"""
Daily Instagram → WhatsApp notification script.
Fetches yesterday's comments and DMs from Instagram and sends a WhatsApp summary.
"""

import os
import sys
import json
import requests
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ── Load config from .env file ────────────────────────────────────────────────

def load_env(path: str) -> None:
    env_file = Path(path)
    if not env_file.exists():
        print(f"ERROR: config file not found at {path}")
        sys.exit(1)
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

SCRIPT_DIR = Path(__file__).parent
load_env(SCRIPT_DIR / "config.env")

INSTAGRAM_ACCESS_TOKEN  = os.environ["INSTAGRAM_ACCESS_TOKEN"]
INSTAGRAM_USER_ID       = os.environ["INSTAGRAM_USER_ID"]
WHATSAPP_ACCESS_TOKEN   = os.environ["WHATSAPP_ACCESS_TOKEN"]
WHATSAPP_PHONE_NUMBER_ID = os.environ["WHATSAPP_PHONE_NUMBER_ID"]
WHATSAPP_RECIPIENT      = os.environ["WHATSAPP_RECIPIENT_NUMBER"]

IG_BASE = "https://graph.instagram.com/v21.0"
WA_BASE = "https://graph.facebook.com/v21.0"

# ── Instagram helpers ─────────────────────────────────────────────────────────

def ig_get(path: str, params: dict = None) -> dict:
    params = params or {}
    params["access_token"] = INSTAGRAM_ACCESS_TOKEN
    r = requests.get(f"{IG_BASE}/{path}", params=params, timeout=15)
    r.raise_for_status()
    return r.json()


def fetch_recent_comments() -> list[dict]:
    """Return all comments received in the last 24 hours across all media."""
    since = int((datetime.now(timezone.utc) - timedelta(days=1)).timestamp())

    # Get recent media posts
    media = ig_get(f"{INSTAGRAM_USER_ID}/media", {
        "fields": "id,caption,timestamp",
        "limit": 20,
    }).get("data", [])

    collected = []
    for post in media:
        post_time = datetime.fromisoformat(post["timestamp"].replace("Z", "+00:00"))
        # Only check posts from last 7 days (older posts rarely get new comments)
        if (datetime.now(timezone.utc) - post_time).days > 7:
            continue

        comments = ig_get(f"{post['id']}/comments", {
            "fields": "id,text,username,timestamp",
            "limit": 50,
        }).get("data", [])

        for c in comments:
            c_time = datetime.fromisoformat(c["timestamp"].replace("Z", "+00:00"))
            if c_time.timestamp() >= since:
                caption = post.get("caption", "")[:40]
                c["post_caption"] = caption + ("…" if len(post.get("caption", "")) > 40 else "")
                collected.append(c)

    return collected


def fetch_recent_dms() -> list[dict]:
    """Return DM conversations that had new messages in the last 24 hours."""
    since = int((datetime.now(timezone.utc) - timedelta(days=1)).timestamp())

    conversations = ig_get(f"{INSTAGRAM_USER_ID}/conversations", {
        "fields": "id,participants,updated_time",
        "platform": "instagram",
        "limit": 20,
    }).get("data", [])

    collected = []
    for convo in conversations:
        updated = datetime.fromisoformat(convo["updated_time"].replace("Z", "+00:00"))
        if updated.timestamp() < since:
            continue

        messages = ig_get(f"{convo['id']}/messages", {
            "fields": "id,message,from,created_time",
            "limit": 5,
        }).get("data", [])

        for msg in messages:
            msg_time = datetime.fromisoformat(msg["created_time"].replace("Z", "+00:00"))
            if msg_time.timestamp() >= since:
                # Skip messages sent by yourself
                if msg.get("from", {}).get("id") == INSTAGRAM_USER_ID:
                    continue
                collected.append({
                    "username": msg.get("from", {}).get("username", "Unknown"),
                    "text":     msg.get("message", ""),
                    "time":     msg_time.strftime("%I:%M %p"),
                })

    return collected


# ── WhatsApp sender ───────────────────────────────────────────────────────────

def send_whatsapp(message: str) -> None:
    url = f"{WA_BASE}/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type":  "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to":   WHATSAPP_RECIPIENT,
        "type": "text",
        "text": {"preview_url": False, "body": message},
    }
    r = requests.post(url, headers=headers, json=payload, timeout=15)
    r.raise_for_status()
    print("WhatsApp message sent successfully.")


# ── Build summary message ─────────────────────────────────────────────────────

def build_message(comments: list[dict], dms: list[dict]) -> str:
    today = datetime.now().strftime("%d %b %Y")
    lines = [f"📱 *Instagram Daily Summary* — {today}\n"]

    # ── Comments section
    lines.append(f"💬 *Comments* ({len(comments)} new)")
    if comments:
        for c in comments[:10]:  # cap at 10 to keep message readable
            t = datetime.fromisoformat(c["timestamp"].replace("Z", "+00:00"))
            lines.append(
                f"  • @{c.get('username','?')} [{t.strftime('%I:%M %p')}] "
                f"on \"{c['post_caption']}\"\n"
                f"    \"{c['text'][:80]}{'…' if len(c['text']) > 80 else ''}\""
            )
        if len(comments) > 10:
            lines.append(f"  … and {len(comments) - 10} more")
    else:
        lines.append("  No new comments in the last 24 hours.")

    lines.append("")

    # ── DMs section
    lines.append(f"✉️ *Direct Messages* ({len(dms)} new)")
    if dms:
        for d in dms[:10]:
            lines.append(
                f"  • @{d['username']} [{d['time']}]\n"
                f"    \"{d['text'][:80]}{'…' if len(d['text']) > 80 else ''}\""
            )
        if len(dms) > 10:
            lines.append(f"  … and {len(dms) - 10} more")
    else:
        lines.append("  No new DMs in the last 24 hours.")

    lines.append("\n_Open Instagram to reply_ 🚀")
    return "\n".join(lines)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Fetching Instagram activity…")

    try:
        comments = fetch_recent_comments()
        print(f"  → {len(comments)} new comment(s)")
    except Exception as e:
        print(f"  ERROR fetching comments: {e}")
        comments = []

    try:
        dms = fetch_recent_dms()
        print(f"  → {len(dms)} new DM(s)")
    except Exception as e:
        print(f"  ERROR fetching DMs: {e}")
        dms = []

    message = build_message(comments, dms)
    print("\nMessage preview:\n" + "─" * 50)
    print(message)
    print("─" * 50)

    send_whatsapp(message)


if __name__ == "__main__":
    main()
