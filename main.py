#!/usr/bin/env python3
"""
Resume Job Alert Bot
────────────────────
Periodically searches multiple job boards, scores matches against your
resume using Claude AI, and sends Telegram + WhatsApp notifications.

Usage:
  python main.py             # Start the scheduler (runs every 22 hours)
  python main.py --now       # Run once immediately, then start scheduler
  python main.py --run-once  # Run exactly once and exit
  python main.py --digest    # Send digest now and exit
  python main.py --stats     # Show database stats and exit
  python main.py --setup     # Interactive first-time setup guide
"""
import argparse
import logging
import sys
from datetime import datetime, timezone

from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

console = Console()


def setup_logging():
    from src import config
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(console=console, rich_tracebacks=True),
            logging.FileHandler(config.LOGS_DIR / "job_alerts.log"),
        ],
    )


def run_job_search():
    """Core function: search → score → notify."""
    from src import config
    from src.resume_parser import parse_resume
    from src.job_searcher import search_all_sources
    from src.job_matcher import score_jobs, get_skill_trends
    from src.job_tracker import (
        init_db, is_seen, mark_seen, mark_notified, log_run, get_pending_applications
    )
    from src.notifier import send_telegram_job, send_whatsapp_job, send_telegram_text

    log = logging.getLogger(__name__)
    log.info("=" * 60)
    log.info("Job search run started at %s", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))

    init_db()

    # 1. Parse resume
    try:
        profile = parse_resume()
        log.info("Resume: %s | %s | %d yrs exp",
                 profile.get("name"), profile.get("current_title"), profile.get("years_experience", 0))
    except FileNotFoundError as exc:
        log.error(str(exc))
        send_telegram_text(f"⚠️ Job alert bot error: {exc}")
        return

    # 2. Search jobs
    all_jobs = search_all_sources(config.SEARCH_KEYWORDS, config.SEARCH_LOCATIONS)
    log.info("Total raw jobs fetched: %d", len(all_jobs))

    if not all_jobs:
        log.warning("No jobs found this run.")
        return

    # 3. Filter already-seen jobs
    new_jobs = [j for j in all_jobs if not is_seen(j.id)]
    log.info("New (unseen) jobs: %d", len(new_jobs))

    if not new_jobs:
        log.info("No new jobs since last run.")
        return

    # 4. AI scoring
    scored_jobs = score_jobs(new_jobs, profile)

    # 5. Mark all as seen in DB
    for job in scored_jobs:
        mark_seen(job)

    # 6. Filter by minimum match score
    notify_jobs = [j for j in scored_jobs if j.match_score >= config.MIN_MATCH_SCORE]
    notify_jobs = notify_jobs[:config.MAX_NOTIFY_JOBS]
    log.info("Jobs above %d%% threshold: %d", config.MIN_MATCH_SCORE, len(notify_jobs))

    # 7. Send notifications
    jobs_sent = 0
    for i, job in enumerate(notify_jobs, 1):
        try:
            send_telegram_job(job, i, len(notify_jobs))
            send_whatsapp_job(job, i, len(notify_jobs))
            mark_notified(job.id)
            jobs_sent += 1
            log.info("Notified: [%d%%] %s @ %s", job.match_score, job.title, job.company)
        except Exception as exc:
            log.error("Failed to notify for job %s: %s", job.id, exc)

    # 8. Application reminders (jobs saved/notified but not yet applied)
    from src.notifier import send_telegram_reminder
    pending = get_pending_applications(min_score=70)
    if pending:
        log.info("Sending reminders for %d pending applications", len(pending))
        send_telegram_reminder(pending)

    # 9. Log this run
    sources = list({j.source for j in all_jobs})
    log_run(len(all_jobs), jobs_sent, sources)

    summary = (
        f"✅ Run complete: {len(all_jobs)} found, "
        f"{len(new_jobs)} new, {jobs_sent} notified."
    )
    log.info(summary)
    console.print(f"\n[green]{summary}[/green]\n")


def run_daily_digest():
    """Send a digest of today's top matches + skill trends."""
    from src import config
    from src.job_tracker import init_db, get_stats, get_pending_applications
    from src.job_matcher import get_skill_trends
    from src.job_searcher import search_all_sources
    from src.resume_parser import parse_resume
    from src.notifier import send_telegram_digest, send_whatsapp_digest

    log = logging.getLogger(__name__)
    log.info("Sending daily digest...")

    init_db()
    try:
        profile = parse_resume()
        jobs = search_all_sources(config.SEARCH_KEYWORDS, config.SEARCH_LOCATIONS)
        from src.job_matcher import score_jobs
        scored = score_jobs(jobs[:20], profile)
        top = [j for j in scored if j.match_score >= config.MIN_MATCH_SCORE]
        trends = get_skill_trends(jobs)
        stats = get_stats()

        send_telegram_digest(top, stats, trends)
        send_whatsapp_digest(top, stats)
        log.info("Daily digest sent.")
    except Exception as exc:
        log.error("Digest failed: %s", exc)


def show_stats():
    """Pretty-print database statistics."""
    from src.job_tracker import init_db, get_stats
    init_db()
    stats = get_stats()
    table = Table(title="Job Alert Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    for k, v in stats.items():
        table.add_row(k.replace("_", " ").title(), str(v))
    console.print(table)


def show_setup_guide():
    from rich.panel import Panel
    from rich.markdown import Markdown
    guide = """
# Resume Job Alert Bot — Setup Guide

## Step 1: Copy your resume
Place your resume as `resume/resume.pdf` (or DOCX/TXT).

## Step 2: Configure API keys (copy .env.example → .env)
```
cp .env.example .env
```
Edit `.env` and fill in:

### Required for AI matching:
- `ANTHROPIC_API_KEY` — get from console.anthropic.com

### Required for Telegram:
1. Message @BotFather on Telegram → /newbot → copy token
2. Start your bot, then visit:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   to get your `chat_id`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

### Required for WhatsApp (pick one):

**Option A — Twilio (recommended for testing):**
1. Sign up at twilio.com
2. Go to Messaging → Try it out → WhatsApp
3. Follow sandbox setup instructions
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_WHATSAPP_TO=whatsapp:+91XXXXXXXXXX`

**Option B — UltraMsg (alternative):**
1. Sign up at ultramsg.com (free tier)
2. Create an instance, connect your WhatsApp
- `ULTRAMSG_INSTANCE_ID`
- `ULTRAMSG_TOKEN`
- `ULTRAMSG_TO_PHONE=+91XXXXXXXXXX`

### Job search APIs (at least one):

**JSearch via RapidAPI (recommended, free tier):**
- Go to rapidapi.com → search "JSearch" → Subscribe (free)
- `JSEARCH_RAPIDAPI_KEY`

**Adzuna (free, good India coverage):**
- Register at developer.adzuna.com
- `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`

RemoteOK and Jobicy work without any API keys!

## Step 3: Customize search
Edit in `.env`:
```
SEARCH_KEYWORDS=Python Developer,Backend Engineer,Full Stack
SEARCH_LOCATIONS=Bangalore,Mumbai,remote
MIN_MATCH_SCORE=65
```

## Step 4: Install & run
```
pip install -r requirements.txt
python main.py --run-once   # Test run
python main.py --now        # Run now + start scheduler
python main.py              # Just start scheduler
```
"""
    console.print(Panel(Markdown(guide), title="Setup Guide", border_style="blue"))


def main():
    setup_logging()
    parser = argparse.ArgumentParser(description="Resume Job Alert Bot")
    parser.add_argument("--now", action="store_true", help="Run once immediately then start scheduler")
    parser.add_argument("--run-once", action="store_true", help="Run once and exit")
    parser.add_argument("--digest", action="store_true", help="Send daily digest now and exit")
    parser.add_argument("--stats", action="store_true", help="Show stats and exit")
    parser.add_argument("--setup", action="store_true", help="Show setup guide")
    parser.add_argument("--refresh-resume", action="store_true", help="Force re-parse resume cache")
    args = parser.parse_args()

    if args.setup:
        show_setup_guide()
        return

    if args.stats:
        show_stats()
        return

    if args.refresh_resume:
        from src.resume_parser import parse_resume
        profile = parse_resume(force_refresh=True)
        console.print(f"[green]Resume refreshed:[/green] {profile.get('name')} | {profile.get('current_title')}")
        return

    if args.digest:
        run_daily_digest()
        return

    if args.run_once:
        run_job_search()
        return

    # Start scheduler
    from src.scheduler import build_scheduler
    log = logging.getLogger(__name__)

    if args.now:
        log.info("Running immediately before starting scheduler...")
        run_job_search()

    console.print(
        f"\n[bold blue]Job Alert Bot started[/bold blue]\n"
        f"  • Search interval : every {__import__('src.config', fromlist=['config']).config.RUN_INTERVAL_HOURS}h\n"
        f"  • Daily digest    : {__import__('src.config', fromlist=['config']).config.DAILY_DIGEST_TIME or 'disabled'} IST\n"
        f"  • Press Ctrl+C to stop\n"
    )

    scheduler = build_scheduler(run_job_search, run_daily_digest)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        console.print("\n[yellow]Scheduler stopped.[/yellow]")


if __name__ == "__main__":
    main()
