"""
Send notifications via Telegram (with inline action buttons) and WhatsApp.
"""
import logging
import asyncio
from typing import Optional

import requests

from . import config
from .job_searcher import Job

log = logging.getLogger(__name__)

SCORE_EMOJI = {
    range(80, 101): "🔥",
    range(60, 80): "✅",
    range(40, 60): "🟡",
    range(0, 40): "🔴",
}


def _score_emoji(score: int) -> str:
    for r, emoji in SCORE_EMOJI.items():
        if score in r:
            return emoji
    return "⚪"


def _job_message(job: Job, index: int, total: int) -> str:
    emoji = _score_emoji(job.match_score)
    posted = job.posted_at.strftime("%d %b %Y") if job.posted_at else "Recently"

    lines = [
        f"{emoji} *Job {index}/{total} — {job.match_score}% Match*",
        f"",
        f"📌 *{job.title}*",
        f"🏢 {job.company}",
        f"📍 {job.location}{'  🌐 Remote' if job.is_remote else ''}",
        f"📅 Posted: {posted}",
    ]
    if job.salary:
        lines.append(f"💰 {job.salary}")
    lines.append(f"🔗 Source: {job.source}")
    lines.append("")
    lines.append(f"*Why you fit:* {job.match_reason}")
    if job.matching_skills:
        lines.append(f"✔ Matching: {', '.join(job.matching_skills[:5])}")
    if job.missing_skills:
        lines.append(f"📚 Gap skills: {', '.join(job.missing_skills[:3])}")
    lines.append("")
    lines.append(f"👉 [Apply Here]({job.url})")
    return "\n".join(lines)


def _digest_message(jobs: list[Job], stats: dict, trends: dict) -> str:
    lines = [
        "📊 *Daily Job Alert Digest*",
        f"🗓 Found *{len(jobs)}* new matching jobs today\n",
    ]
    for i, job in enumerate(jobs[:5], 1):
        emoji = _score_emoji(job.match_score)
        lines.append(
            f"{i}. {emoji} *{job.title}* @ {job.company} "
            f"({job.match_score}%) — [{job.source}]({job.url})"
        )

    if trends:
        top_skills = list(trends.items())[:6]
        lines.append(f"\n🔥 *Trending Skills in Today's Listings:*")
        lines.append(", ".join(f"{s} ({c})" for s, c in top_skills))

    lines.append(
        f"\n📈 *All-Time Stats:* "
        f"{stats.get('total_jobs_seen', 0)} seen · "
        f"{stats.get('applied', 0)} applied · "
        f"{stats.get('saved', 0)} saved"
    )
    return "\n".join(lines)


def _reminder_message(pending: list[dict]) -> str:
    lines = ["⏰ *Application Reminders* — Don't forget to apply!\n"]
    for job in pending[:5]:
        emoji = _score_emoji(job["match_score"])
        lines.append(
            f"{emoji} *{job['title']}* @ {job['company']} "
            f"({job['match_score']}%) — [Apply]({job['url']})"
        )
    lines.append("\nUse the links above to apply. Good luck! 🚀")
    return "\n".join(lines)


# ── Telegram ─────────────────────────────────────────────────────

def send_telegram_job(job: Job, index: int, total: int):
    if not config.ENABLE_TELEGRAM or not config.TELEGRAM_BOT_TOKEN:
        return
    text = _job_message(job, index, total)
    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Apply Now", "url": job.url},
            {"text": "💾 Save", "callback_data": f"save:{job.id}"},
            {"text": "❌ Skip", "callback_data": f"skip:{job.id}"},
        ]]
    }
    _tg_send(text, reply_markup=keyboard)


def send_telegram_digest(jobs: list[Job], stats: dict, trends: dict):
    if not config.ENABLE_TELEGRAM or not config.TELEGRAM_BOT_TOKEN:
        return
    text = _digest_message(jobs, stats, trends)
    _tg_send(text)


def send_telegram_reminder(pending: list[dict]):
    if not pending or not config.ENABLE_TELEGRAM or not config.TELEGRAM_BOT_TOKEN:
        return
    text = _reminder_message(pending)
    _tg_send(text)


def send_telegram_text(text: str):
    if not config.ENABLE_TELEGRAM or not config.TELEGRAM_BOT_TOKEN:
        return
    _tg_send(text)


def _tg_send(text: str, reply_markup: Optional[dict] = None):
    import json as _json
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload: dict = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False,
    }
    if reply_markup:
        payload["reply_markup"] = _json.dumps(reply_markup)
    try:
        resp = requests.post(url, json=payload, timeout=15)
        resp.raise_for_status()
    except Exception as exc:
        log.error("Telegram send failed: %s", exc)


# ── WhatsApp ─────────────────────────────────────────────────────

def send_whatsapp_job(job: Job, index: int, total: int):
    if not config.ENABLE_WHATSAPP:
        return
    text = _plain_job_message(job, index, total)
    if config.WHATSAPP_PROVIDER == "ultramsg":
        _wa_ultramsg(text)
    else:
        _wa_twilio(text)


def send_whatsapp_digest(jobs: list[Job], stats: dict):
    if not config.ENABLE_WHATSAPP:
        return
    lines = [f"📊 *Daily Job Digest* — {len(jobs)} new matches today\n"]
    for i, job in enumerate(jobs[:5], 1):
        emoji = _score_emoji(job.match_score)
        lines.append(f"{i}. {emoji} {job.title} @ {job.company} ({job.match_score}%)")
        lines.append(f"   {job.url}\n")
    lines.append(f"Total seen: {stats.get('total_jobs_seen',0)} | Applied: {stats.get('applied',0)}")
    text = "\n".join(lines)
    if config.WHATSAPP_PROVIDER == "ultramsg":
        _wa_ultramsg(text)
    else:
        _wa_twilio(text)


def _plain_job_message(job: Job, index: int, total: int) -> str:
    emoji = _score_emoji(job.match_score)
    posted = job.posted_at.strftime("%d %b") if job.posted_at else "Recently"
    parts = [
        f"{emoji} *Job Alert {index}/{total}* — {job.match_score}% match",
        f"",
        f"*{job.title}*",
        f"Company: {job.company}",
        f"Location: {job.location}",
        f"Posted: {posted}",
    ]
    if job.salary:
        parts.append(f"Salary: {job.salary}")
    parts.append(f"Why: {job.match_reason}")
    parts.append(f"Apply: {job.url}")
    return "\n".join(parts)


def _wa_twilio(text: str):
    if not config.TWILIO_ACCOUNT_SID or not config.TWILIO_WHATSAPP_TO:
        log.warning("Twilio not configured, skipping WhatsApp.")
        return
    try:
        from twilio.rest import Client
        client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=text,
            from_=config.TWILIO_WHATSAPP_FROM,
            to=config.TWILIO_WHATSAPP_TO,
        )
        log.info("WhatsApp (Twilio) sent.")
    except Exception as exc:
        log.error("Twilio WhatsApp failed: %s", exc)


def _wa_ultramsg(text: str):
    if not config.ULTRAMSG_INSTANCE_ID or not config.ULTRAMSG_TOKEN:
        log.warning("UltraMsg not configured, skipping WhatsApp.")
        return
    try:
        resp = requests.post(
            f"https://api.ultramsg.com/{config.ULTRAMSG_INSTANCE_ID}/messages/chat",
            data={
                "token": config.ULTRAMSG_TOKEN,
                "to": config.ULTRAMSG_TO_PHONE,
                "body": text,
            },
            timeout=15,
        )
        resp.raise_for_status()
        log.info("WhatsApp (UltraMsg) sent.")
    except Exception as exc:
        log.error("UltraMsg WhatsApp failed: %s", exc)
