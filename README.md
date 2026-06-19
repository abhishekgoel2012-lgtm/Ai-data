# Resume Job Alert Bot 🤖

Automatically searches LinkedIn, Indeed, RemoteOK, Adzuna, and Jobicy every 22 hours, scores each job against your resume using Claude AI (0–100% match), and sends rich notifications to your **Telegram** and **WhatsApp** on iPhone.

```
Your Resume  →  AI Matching  →  Telegram / WhatsApp
     ↑               ↑                  ↓
 PDF/DOCX      Claude Haiku       iPhone 📱
```

---

## How it works

| What runs | Where | Cost |
|---|---|---|
| Job search + AI scoring | GitHub's servers (Actions) | Free |
| Notifications | Telegram app on your iPhone | Free |
| Manual "Search Now" trigger | iOS Shortcut on home screen | Free |

You don't need to keep any app open. The bot runs in the cloud on a schedule and pushes alerts straight to your iPhone.

---

## Features

| Feature | Detail |
|---|---|
| Multi-source search | JSearch (LinkedIn+Indeed+Glassdoor), Adzuna, RemoteOK, Jobicy |
| AI match scoring | Claude scores every job 0–100% vs your resume |
| Skill gap analysis | Shows what you have + what you're missing |
| Telegram buttons | Apply / Save / Skip inline buttons |
| WhatsApp alerts | Via Twilio or UltraMsg |
| Deduplication | Never sends the same job twice |
| Daily digest | 8 AM summary of top matches + trending skills |
| Application reminders | Follow-up nudge for saved-but-not-applied jobs |
| Stats | `python main.py --stats` |

---

## Setup Guide (iPhone)

### Step 1 — Install notification apps on your iPhone

Install both from the App Store:
- **Telegram** — primary notification channel (rich formatting + inline buttons)
- **WhatsApp** — secondary notification channel

---

### Step 2 — Create a Telegram Bot

This is the most important step — your bot will message you with every job alert.

1. Open Telegram on your iPhone
2. Search for **@BotFather** and start a chat
3. Send `/newbot`
4. Enter a name: `My Job Alert Bot`
5. Enter a username: `myjobsXXXXXbot` (must end in `bot`, must be unique)
6. BotFather sends you a token — copy it. This is your **`TELEGRAM_BOT_TOKEN`**

Now get your **Chat ID**:

1. Search for your new bot in Telegram and tap **Start**
2. Open this URL in your iPhone browser (replace `<TOKEN>` with your token):
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
3. You'll see JSON. Look for `"chat":{"id":123456789}` — that number is your **`TELEGRAM_CHAT_ID`**

---

### Step 3 — Set up WhatsApp notifications

**Option A — Twilio (Recommended)**

1. Sign up at [twilio.com](https://www.twilio.com) — free trial gives you $15 credit
2. Go to **Messaging → Try it out → Send a WhatsApp message**
3. On your iPhone, open WhatsApp and send the shown join message to the Twilio sandbox number
4. From [console.twilio.com](https://console.twilio.com) copy:
   - **Account SID** → `TWILIO_ACCOUNT_SID`
   - **Auth Token** → `TWILIO_AUTH_TOKEN`
5. Your number: `TWILIO_WHATSAPP_TO=whatsapp:+91XXXXXXXXXX`

**Option B — UltraMsg (Easier free tier)**

1. Sign up at [ultramsg.com](https://ultramsg.com)
2. Create instance → scan the QR code with your iPhone WhatsApp
3. Copy **Instance ID** → `ULTRAMSG_INSTANCE_ID`
4. Copy **Token** → `ULTRAMSG_TOKEN`
5. Set `ULTRAMSG_TO_PHONE=+91XXXXXXXXXX` and `WHATSAPP_PROVIDER=ultramsg`

---

### Step 4 — Get job search API keys

**JSearch via RapidAPI** (searches LinkedIn + Indeed + Glassdoor — best coverage)
1. Go to [rapidapi.com](https://rapidapi.com) and create a free account
2. Search **"JSearch"** → click **Subscribe to Test** → select **Basic (Free)** plan
3. Go to the **Endpoints** tab → copy the `X-RapidAPI-Key` value
4. This is your `JSEARCH_RAPIDAPI_KEY`

**Adzuna** (good for India, completely free)
1. Register at [developer.adzuna.com](https://developer.adzuna.com)
2. Create an application → copy **App ID** and **App Key**
3. These are `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`

> RemoteOK and Jobicy work with no API key — jobs from those start flowing immediately.

**Anthropic (for AI match scoring)**
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. API Keys → Create Key → copy it
3. This is your `ANTHROPIC_API_KEY`

---

### Step 5 — Add secrets to GitHub

1. Open [github.com](https://github.com) on your iPhone (or computer)
2. Go to your repo → **Settings** → **Secrets and variables** → **Actions**
3. Tap **New repository secret** and add each row below:

| Secret Name | Where to get it | Example value |
|---|---|---|
| `ANTHROPIC_API_KEY` | console.anthropic.com | `sk-ant-...` |
| `TELEGRAM_BOT_TOKEN` | @BotFather | `7123456789:AAF...` |
| `TELEGRAM_CHAT_ID` | getUpdates URL | `123456789` |
| `TWILIO_ACCOUNT_SID` | console.twilio.com | `ACxxxxxx` |
| `TWILIO_AUTH_TOKEN` | console.twilio.com | `xxxxxxxx` |
| `TWILIO_WHATSAPP_TO` | Your number | `whatsapp:+91XXXXXXXXXX` |
| `ULTRAMSG_INSTANCE_ID` | ultramsg.com dashboard | `instance12345` |
| `ULTRAMSG_TOKEN` | ultramsg.com dashboard | `abcdef123` |
| `ULTRAMSG_TO_PHONE` | Your number | `+91XXXXXXXXXX` |
| `JSEARCH_RAPIDAPI_KEY` | rapidapi.com | `abc123...` |
| `ADZUNA_APP_ID` | developer.adzuna.com | `12345678` |
| `ADZUNA_APP_KEY` | developer.adzuna.com | `abcdefgh` |
| `SEARCH_KEYWORDS` | Your target roles | `Python Developer,Backend Engineer` |
| `SEARCH_LOCATIONS` | Your preferred cities | `Bangalore,Mumbai,remote` |
| `MIN_MATCH_SCORE` | Minimum % to notify | `60` |
| `WHATSAPP_PROVIDER` | Which WA provider | `twilio` or `ultramsg` |
| `ENABLE_TELEGRAM` | Enable Telegram | `true` |
| `ENABLE_WHATSAPP` | Enable WhatsApp | `true` |
| `RESUME_B64` | Your resume (see Step 6) | `JVBERi0xLjQ...` |

---

### Step 6 — Upload your resume

Your resume needs to be converted to base64 text and stored as a GitHub Secret so GitHub Actions can use it.

**On your computer:**

Mac / Linux:
```bash
base64 -i MyResume.pdf | tr -d '\n'
```

Windows (PowerShell):
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\Users\You\MyResume.pdf"))
```

Copy the output (it's a long string starting with `JVBERi`) and add it as the `RESUME_B64` secret.

**If you only have your resume on iPhone:**
1. Email the PDF to yourself
2. Open it on your computer to run the above command

---

### Step 7 — Enable and test the workflow

1. Go to your repo on GitHub → **Actions** tab
2. Click **Resume Job Alerts** in the left sidebar
3. If you see "This workflow is disabled", click **Enable workflow**
4. Click **Run workflow** → **Run workflow** (green button)
5. Watch the run — it takes about 2 minutes
6. You should receive a Telegram message and a WhatsApp message!

The workflow then runs automatically at:
- **8:00 AM IST** every day (morning alerts)
- **6:00 PM IST** every day (evening alerts, catches jobs posted during the day)

---

### Step 8 — Add "Search Jobs Now" to iPhone Home Screen

Add a one-tap Shortcut to your iPhone that triggers the bot manually anytime you want.

#### Create a GitHub Personal Access Token (PAT)

1. Go to [github.com/settings/tokens](https://github.com/settings/tokens) → **Generate new token (classic)**
2. Name: `Job Alert Trigger`
3. Expiry: 1 year
4. Scopes: tick **workflow** only
5. Copy the token (starts with `ghp_...`)

#### Create the iOS Shortcut

1. Open the **Shortcuts** app on your iPhone
2. Tap **+** (top right) → **Add Action**
3. Search for **"Get Contents of URL"** → tap it
4. Configure it as:

   - **URL:** `https://api.github.com/repos/abhishekgoel2012-lgtm/Ai-data/actions/workflows/job_alerts.yml/dispatches`
   - **Method:** POST
   - **Headers:**
     - `Authorization` → `token ghp_YOUR_PAT_HERE`
     - `Accept` → `application/vnd.github.v3+json`
   - **Request Body:** JSON
     - `ref` → `claude/resume-job-alerts-s21zja`

5. Add another action: **Show Notification**
   - Title: `Job Alert Bot`
   - Body: `Search started! Check Telegram in ~2 minutes.`

6. Tap the Shortcut name at the top → rename to **"Search Jobs Now"**
7. Tap **Done**

#### Add to Home Screen

1. In the Shortcuts app, long-press your shortcut → **Share**
2. Tap **Add to Home Screen**
3. Give it an icon and name → **Add**

Now you have a button on your iPhone home screen. Tap it anytime to instantly trigger a job search.

---

## What notifications look like on iPhone

**Telegram:**
```
🔥 Job 1/8 — 87% Match

📌 Senior Python Developer
🏢 Flipkart
📍 Bangalore  🌐 Remote
📅 Posted: 18 Jun 2026
💰 ₹18,00,000–₹28,00,000 Annual

Why you fit: Strong Python + FastAPI background matches the core
stack. Experience exceeds the 5-year requirement.
✔ Matching: Python, FastAPI, PostgreSQL, Docker, AWS
📚 Gap skills: Kafka, Kubernetes

👉 Apply Here

[ ✅ Apply Now ]  [ 💾 Save ]  [ ❌ Skip ]
```

Tap **Apply Now** to open the job page directly. Tap **Save** and the bot will remind you again if you haven't applied yet.

---

## Customising your search

Change these in your GitHub Secrets anytime:

| Secret | What it does | Example |
|---|---|---|
| `SEARCH_KEYWORDS` | Job titles to search | `Python Developer,ML Engineer,Data Engineer` |
| `SEARCH_LOCATIONS` | Cities + remote | `Bangalore,Hyderabad,Pune,remote` |
| `MIN_MATCH_SCORE` | Min % to notify you | `65` |

---

## Commands (if running locally)

```bash
python main.py --run-once       # Single run
python main.py --digest         # Send daily digest now
python main.py --stats          # View all-time stats
python main.py --refresh-resume # Re-parse after updating resume
```

---

## Android users

See `termux_setup.sh` — run it inside Termux for a native Android setup.

---

## Privacy

- Resume and API keys are in GitHub Secrets (encrypted, never logged)
- Job database is gitignored — never committed to the repo
- No data goes anywhere except the job search APIs and your own Telegram/WhatsApp
