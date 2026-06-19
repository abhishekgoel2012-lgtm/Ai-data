# Resume Job Alert Bot 🤖

Automatically searches LinkedIn, Indeed, RemoteOK, Adzuna, and Jobicy every 22 hours, scores each job against your resume using Claude AI (0–100% match), and sends you rich notifications on **Telegram** and **WhatsApp**.

```
Your Resume  →  AI Matching  →  Telegram / WhatsApp
     ↑               ↑                  ↓
 PDF/DOCX      Claude Haiku       Your Phone 📱
```

---

## Features

| Feature | Detail |
|---|---|
| Multi-source search | JSearch (LinkedIn+Indeed+Glassdoor), Adzuna, RemoteOK, Jobicy |
| AI match scoring | Claude scores every job 0–100% against your resume |
| Skill gap analysis | Shows matching skills + what you're missing |
| Telegram buttons | Apply / Save / Skip inline buttons |
| WhatsApp alerts | Twilio or UltraMsg |
| Deduplication | Never notifies the same job twice |
| Daily digest | 8 AM summary of top matches + trending skills |
| Application reminders | Nudges you if you saved a job but haven't applied |
| Stats dashboard | `python main.py --stats` |

---

## Quick Setup — Choose your method

### Method 1 — GitHub Actions ⭐ Recommended (Zero Setup, Always Running)

The bot runs **free on GitHub's servers** every day and sends alerts to your phone via Telegram/WhatsApp. No laptop or phone needs to stay on.

#### Step 1 — Get your API keys

<details>
<summary><b>Telegram Bot (Required for notifications)</b></summary>

1. Open Telegram → search **@BotFather** → send `/newbot`
2. Give it a name (e.g. "My Job Alert Bot") and username
3. Copy the **bot token** → this is your `TELEGRAM_BOT_TOKEN`
4. Start your bot (click the link BotFather gives you)
5. Get your **chat ID**: visit  
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`  
   and look for `"chat":{"id":XXXXXXXX}` → this is your `TELEGRAM_CHAT_ID`
</details>

<details>
<summary><b>WhatsApp via Twilio (Recommended)</b></summary>

1. Sign up at [twilio.com](https://www.twilio.com) (free trial)
2. Go to **Messaging → Try it out → Send a WhatsApp message**
3. Follow the sandbox setup — send the join code from your phone
4. Copy from Twilio Console:
   - Account SID → `TWILIO_ACCOUNT_SID`
   - Auth Token → `TWILIO_AUTH_TOKEN`
5. Set `TWILIO_WHATSAPP_TO=whatsapp:+91XXXXXXXXXX` (your number)
</details>

<details>
<summary><b>WhatsApp via UltraMsg (Alternative — easier free tier)</b></summary>

1. Sign up at [ultramsg.com](https://ultramsg.com)
2. Create an instance → scan QR code with your WhatsApp
3. Copy Instance ID → `ULTRAMSG_INSTANCE_ID`
4. Copy Token → `ULTRAMSG_TOKEN`
5. Set `ULTRAMSG_TO_PHONE=+91XXXXXXXXXX` and `WHATSAPP_PROVIDER=ultramsg`
</details>

<details>
<summary><b>Job Search APIs (at least one)</b></summary>

**JSearch via RapidAPI (best coverage — LinkedIn + Indeed + Glassdoor):**
1. Go to [rapidapi.com](https://rapidapi.com) → create account
2. Search "JSearch" → click **Subscribe to Test** (free tier: 200 req/month)
3. Copy the `X-RapidAPI-Key` header value → `JSEARCH_RAPIDAPI_KEY`

**Adzuna (good India coverage, completely free):**
1. Register at [developer.adzuna.com](https://developer.adzuna.com)
2. Create an application → copy App ID + App Key
3. Set `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `ADZUNA_COUNTRY=in`

> **RemoteOK** and **Jobicy** work without any API key automatically!
</details>

<details>
<summary><b>Anthropic Claude API (for AI match scoring)</b></summary>

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Create an API key → `ANTHROPIC_API_KEY`

> Without this key the bot still works but gives all jobs a 50% score.
</details>

#### Step 2 — Add secrets to GitHub

1. Go to your repo on GitHub
2. Click **Settings → Secrets and variables → Actions → New repository secret**
3. Add each of these secrets:

| Secret Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | Your Anthropic key |
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token |
| `TELEGRAM_CHAT_ID` | Your Telegram chat ID |
| `TWILIO_ACCOUNT_SID` | (if using Twilio) |
| `TWILIO_AUTH_TOKEN` | (if using Twilio) |
| `TWILIO_WHATSAPP_TO` | `whatsapp:+91XXXXXXXXXX` |
| `ULTRAMSG_INSTANCE_ID` | (if using UltraMsg) |
| `ULTRAMSG_TOKEN` | (if using UltraMsg) |
| `ULTRAMSG_TO_PHONE` | `+91XXXXXXXXXX` |
| `JSEARCH_RAPIDAPI_KEY` | Your RapidAPI key |
| `ADZUNA_APP_ID` | Your Adzuna App ID |
| `ADZUNA_APP_KEY` | Your Adzuna App Key |
| `SEARCH_KEYWORDS` | `Python Developer,Backend Engineer,Full Stack` |
| `SEARCH_LOCATIONS` | `Bangalore,Mumbai,remote` |
| `MIN_MATCH_SCORE` | `60` |
| `WHATSAPP_PROVIDER` | `twilio` or `ultramsg` |
| `RESUME_B64` | Your resume as base64 (see below) |

#### Step 3 — Upload your resume as a secret

Convert your resume PDF to base64 and paste it as the `RESUME_B64` secret:

**On Mac / Linux / Termux:**
```bash
base64 -w 0 MyResume.pdf
# Copy the long string output
```

**On Windows (PowerShell):**
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("MyResume.pdf")) | clip
# Already copied to clipboard
```

#### Step 4 — Enable and run

1. Go to the **Actions** tab in your GitHub repo
2. Click **Resume Job Alerts** → **Enable workflow**
3. Click **Run workflow** → **Run workflow** to test immediately
4. Check the run logs — you should receive a Telegram/WhatsApp message!

The workflow then runs automatically at **8:00 AM** and **6:00 PM** IST every day.

---

### Method 2 — Android Phone via Termux

Run the bot directly on your Android phone.

#### Step 1 — Install apps (one time)
1. Install **Termux** from [F-Droid](https://f-droid.org/en/packages/com.termux/) (not Play Store — the Play Store version is outdated)
2. Install **Termux:API** from F-Droid too
3. Open Termux and allow storage permission:
   ```
   termux-setup-storage
   ```

#### Step 2 — Run the one-line setup

```bash
curl -fsSL https://raw.githubusercontent.com/abhishekgoel2012-lgtm/Ai-data/claude/resume-job-alerts-s21zja/termux_setup.sh | bash
```

This clones the repo, installs dependencies, sets up a cron job (runs every 22 hours), and does a test run.

#### Step 3 — Configure your keys

```bash
nano ~/job-alerts/.env
```

Fill in your API keys. Save with **Ctrl+O → Enter → Ctrl+X**.

#### Step 4 — Copy your resume

```bash
cp /sdcard/Download/MyResume.pdf ~/job-alerts/resume/resume.pdf
```

#### Step 5 — Test

```bash
cd ~/job-alerts
python main.py --run-once
```

> **Important**: To keep the bot running in background on Android:
> - Settings → Apps → Termux → Battery → **Unrestricted**
> - Or install **Termux:Boot** from F-Droid to auto-start crond on phone reboot

---

### Method 3 — Local Computer / Always-on Server

```bash
git clone -b claude/resume-job-alerts-s21zja \
  https://github.com/abhishekgoel2012-lgtm/Ai-data.git
cd Ai-data
bash setup.sh
# Edit .env, place resume at resume/resume.pdf, then:
python main.py --now   # Run once immediately + start 22h scheduler
```

---

## Commands

```bash
python main.py                  # Start scheduler (runs every 22 hours)
python main.py --now            # Run once immediately, then start scheduler
python main.py --run-once       # Single run and exit
python main.py --digest         # Send daily digest now
python main.py --stats          # Show all-time stats
python main.py --setup          # Interactive setup guide in terminal
python main.py --refresh-resume # Re-parse resume after updating the file
```

---

## What a Telegram notification looks like

```
🔥 Job 1/8 — 87% Match

📌 Senior Python Developer
🏢 Flipkart
📍 Bangalore  🌐 Remote
📅 Posted: 18 Jun 2026
💰 ₹18,00,000–₹28,00,000 Annual
🔗 Source: JSearch

Why you fit: Strong Python background with Django/FastAPI matches
the core stack. 8+ years experience exceeds the 5-year requirement.
✔ Matching: Python, FastAPI, PostgreSQL, Docker, AWS
📚 Gap skills: Kafka, Kubernetes

👉 Apply Here

[ ✅ Apply Now ]  [ 💾 Save ]  [ ❌ Skip ]
```

---

## Customising search

Edit in `.env` or GitHub Secrets:

```env
SEARCH_KEYWORDS=Python Developer,Backend Engineer,Data Engineer
SEARCH_LOCATIONS=Bangalore,Hyderabad,Pune,remote
MIN_MATCH_SCORE=65          # Only notify if 65%+ match
MAX_NOTIFY_JOBS=10          # Max alerts per run
JOBS_POSTED_WITHIN_DAYS=2   # Only jobs posted in last 2 days
DAILY_DIGEST_TIME=09:00     # IST time for digest (leave empty to disable)
```

---

## File Structure

```
├── main.py                      # CLI entry point
├── src/
│   ├── config.py                # Settings from .env
│   ├── resume_parser.py         # PDF/DOCX/TXT → structured profile (AI)
│   ├── job_searcher.py          # Multi-source job fetching
│   ├── job_matcher.py           # AI scoring via Claude Haiku
│   ├── notifier.py              # Telegram + WhatsApp sender
│   ├── job_tracker.py           # SQLite deduplication & status
│   └── scheduler.py             # APScheduler 22h interval + digest
├── .github/workflows/
│   └── job_alerts.yml           # GitHub Actions (runs free in cloud)
├── resume/                      # Place your resume here
├── data/                        # SQLite DB — gitignored
├── logs/                        # Log files — gitignored
├── .env.example                 # Config template
├── termux_setup.sh              # Android one-liner
└── setup.sh                     # Local computer setup
```

---

## Privacy

- Your resume and API keys live in `.env` (gitignored) or GitHub Secrets
- The job database (`data/jobs.db`) is gitignored — never committed
- No data is sent anywhere except the job search APIs and your own notification channels (Telegram/WhatsApp)
