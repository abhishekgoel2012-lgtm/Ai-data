import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env")


def _get(key: str, default=None, required=False):
    val = os.getenv(key, default)
    if required and not val:
        raise EnvironmentError(f"Required env var {key!r} is not set. See .env.example")
    return val


def _bool(key: str, default: bool = True) -> bool:
    return _get(key, str(default)).lower() in ("1", "true", "yes")


def _int(key: str, default: int = 0) -> int:
    return int(_get(key, str(default)))


def _list(key: str, default: str = "") -> list[str]:
    raw = _get(key, default)
    return [x.strip() for x in raw.split(",") if x.strip()]


# ── Claude AI ───────────────────────────────────────────────────
ANTHROPIC_API_KEY = _get("ANTHROPIC_API_KEY")

# ── Telegram ────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = _get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = _get("TELEGRAM_CHAT_ID")

# ── WhatsApp ────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID = _get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = _get("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = _get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
TWILIO_WHATSAPP_TO = _get("TWILIO_WHATSAPP_TO")

ULTRAMSG_INSTANCE_ID = _get("ULTRAMSG_INSTANCE_ID")
ULTRAMSG_TOKEN = _get("ULTRAMSG_TOKEN")
ULTRAMSG_TO_PHONE = _get("ULTRAMSG_TO_PHONE")

WHATSAPP_PROVIDER = _get("WHATSAPP_PROVIDER", "twilio").lower()

# ── Job Search APIs ─────────────────────────────────────────────
ADZUNA_APP_ID = _get("ADZUNA_APP_ID")
ADZUNA_APP_KEY = _get("ADZUNA_APP_KEY")
ADZUNA_COUNTRY = _get("ADZUNA_COUNTRY", "in")

JSEARCH_RAPIDAPI_KEY = _get("JSEARCH_RAPIDAPI_KEY")

# ── Search Preferences ─────────────────────────────────────────
SEARCH_KEYWORDS = _list("SEARCH_KEYWORDS", "Software Engineer,Python Developer")
SEARCH_LOCATIONS = _list("SEARCH_LOCATIONS", "Bangalore,remote")
MIN_MATCH_SCORE = _int("MIN_MATCH_SCORE", 60)
MAX_JOBS_PER_RUN = _int("MAX_JOBS_PER_RUN", 30)
MAX_NOTIFY_JOBS = _int("MAX_NOTIFY_JOBS", 10)
JOBS_POSTED_WITHIN_DAYS = _int("JOBS_POSTED_WITHIN_DAYS", 2)
MIN_SALARY_INR = _int("MIN_SALARY_INR", 0)

# ── Schedule ────────────────────────────────────────────────────
RUN_INTERVAL_HOURS = _int("RUN_INTERVAL_HOURS", 22)
DAILY_DIGEST_TIME = _get("DAILY_DIGEST_TIME", "09:00")

# ── Resume ──────────────────────────────────────────────────────
RESUME_PATH = Path(_get("RESUME_PATH", "resume/resume.pdf"))
if not RESUME_PATH.is_absolute():
    RESUME_PATH = BASE_DIR / RESUME_PATH

# ── Notifications ───────────────────────────────────────────────
ENABLE_TELEGRAM = _bool("ENABLE_TELEGRAM", True)
ENABLE_WHATSAPP = _bool("ENABLE_WHATSAPP", True)

# ── Paths ───────────────────────────────────────────────────────
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "jobs.db"
RESUME_CACHE_PATH = DATA_DIR / "resume_cache.json"
