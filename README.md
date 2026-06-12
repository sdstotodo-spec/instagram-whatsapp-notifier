# Instagram → WhatsApp Daily Notifier

Fetches yesterday's Instagram comments and DMs via the Meta Graph API and sends a WhatsApp summary message each morning.

## How it works

1. Pulls comments from your last 7 days of Instagram posts (filtered to the past 24 h).
2. Pulls DM conversations updated in the past 24 h.
3. Builds a formatted summary and sends it to your WhatsApp number via the WhatsApp Cloud API.

## Setup

### 1. Install dependencies

Requires **Python 3.9+** (the script uses built-in `list[dict]` type hints).

```bash
pip install -r requirements.txt
```

### 2. Configure credentials

Copy `config.env` and fill in your real values:

| Variable | Where to find it |
|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | Meta Developer → your app → Instagram → Access Tokens |
| `INSTAGRAM_USER_ID` | Same page, or call `GET /me?fields=id` |
| `WHATSAPP_ACCESS_TOKEN` | Meta Developer → your app → WhatsApp → API Setup |
| `WHATSAPP_PHONE_NUMBER_ID` | Same page, Phone Number ID field |
| `WHATSAPP_RECIPIENT_NUMBER` | Your number with country code, no `+` (e.g. `919876543210`) |

### 3. Run manually

```bash
python instagram_whatsapp_notify.py
```

### 4. Schedule daily runs (Windows)

```powershell
.\setup_task_scheduler.ps1
```

This registers a Windows Task Scheduler job that runs the script automatically each morning.

## Files

| File | Purpose |
|---|---|
| `instagram_whatsapp_notify.py` | Main script |
| `config.env` | Credentials (never commit this) |
| `requirements.txt` | Python dependencies |
| `run_notify.bat` | Wrapper batch file for Task Scheduler |
| `setup_task_scheduler.ps1` | Registers the scheduled task |
