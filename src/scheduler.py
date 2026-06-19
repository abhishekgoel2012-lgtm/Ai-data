"""
APScheduler setup: run job search every 22 hours + optional daily digest.
"""
import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

from . import config

log = logging.getLogger(__name__)


def build_scheduler(run_fn, digest_fn) -> BlockingScheduler:
    jobstores = {
        "default": SQLAlchemyJobStore(url=f"sqlite:///{config.DATA_DIR}/scheduler.db")
    }
    scheduler = BlockingScheduler(jobstores=jobstores, timezone="Asia/Kolkata")

    # Main job search run every N hours
    scheduler.add_job(
        run_fn,
        trigger=IntervalTrigger(hours=config.RUN_INTERVAL_HOURS),
        id="job_search",
        replace_existing=True,
        name="Resume Job Search",
        misfire_grace_time=3600,
    )

    # Daily digest (optional)
    if config.DAILY_DIGEST_TIME:
        try:
            hour, minute = map(int, config.DAILY_DIGEST_TIME.split(":"))
            scheduler.add_job(
                digest_fn,
                trigger=CronTrigger(hour=hour, minute=minute),
                id="daily_digest",
                replace_existing=True,
                name="Daily Digest",
                misfire_grace_time=1800,
            )
            log.info("Daily digest scheduled at %s IST", config.DAILY_DIGEST_TIME)
        except Exception as exc:
            log.warning("Could not schedule daily digest: %s", exc)

    return scheduler
