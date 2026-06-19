"""
SQLite-based job tracker. Tracks seen/notified/applied status so we
never spam the same job twice.
"""
import sqlite3
import logging
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config
from .job_searcher import Job

log = logging.getLogger(__name__)


@contextmanager
def _db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
                id          TEXT PRIMARY KEY,
                title       TEXT,
                company     TEXT,
                location    TEXT,
                url         TEXT,
                source      TEXT,
                match_score INTEGER DEFAULT 0,
                salary      TEXT,
                is_remote   INTEGER DEFAULT 0,
                posted_at   TEXT,
                seen_at     TEXT NOT NULL,
                notified_at TEXT,
                applied     INTEGER DEFAULT 0,
                saved       INTEGER DEFAULT 0,
                skipped     INTEGER DEFAULT 0,
                status      TEXT DEFAULT 'new'
            );

            CREATE TABLE IF NOT EXISTS run_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                run_at      TEXT NOT NULL,
                jobs_found  INTEGER DEFAULT 0,
                jobs_sent   INTEGER DEFAULT 0,
                sources     TEXT
            );
        """)
    log.info("Database initialised at %s", config.DB_PATH)


def is_seen(job_id: str) -> bool:
    with _db() as conn:
        row = conn.execute("SELECT 1 FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return row is not None


def mark_seen(job: Job):
    now = datetime.now(timezone.utc).isoformat()
    posted = job.posted_at.isoformat() if job.posted_at else None
    with _db() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO jobs
               (id, title, company, location, url, source, match_score,
                salary, is_remote, posted_at, seen_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (job.id, job.title, job.company, job.location, job.url,
             job.source, job.match_score, job.salary,
             int(job.is_remote), posted, now),
        )


def mark_notified(job_id: str):
    now = datetime.now(timezone.utc).isoformat()
    with _db() as conn:
        conn.execute(
            "UPDATE jobs SET notified_at = ?, status = 'notified' WHERE id = ?",
            (now, job_id),
        )


def mark_applied(job_id: str):
    with _db() as conn:
        conn.execute(
            "UPDATE jobs SET applied = 1, status = 'applied' WHERE id = ?",
            (job_id,),
        )


def mark_saved(job_id: str):
    with _db() as conn:
        conn.execute(
            "UPDATE jobs SET saved = 1, status = 'saved' WHERE id = ?",
            (job_id,),
        )


def mark_skipped(job_id: str):
    with _db() as conn:
        conn.execute(
            "UPDATE jobs SET skipped = 1, status = 'skipped' WHERE id = ?",
            (job_id,),
        )


def log_run(jobs_found: int, jobs_sent: int, sources: list[str]):
    now = datetime.now(timezone.utc).isoformat()
    with _db() as conn:
        conn.execute(
            "INSERT INTO run_log (run_at, jobs_found, jobs_sent, sources) VALUES (?,?,?,?)",
            (now, jobs_found, jobs_sent, ",".join(sources)),
        )


def get_stats() -> dict:
    with _db() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(applied) AS applied,
                SUM(saved) AS saved,
                SUM(skipped) AS skipped,
                AVG(match_score) AS avg_score
            FROM jobs
        """).fetchone()
        runs = conn.execute("SELECT COUNT(*), MAX(run_at) FROM run_log").fetchone()
    return {
        "total_jobs_seen": row["total"],
        "applied": row["applied"] or 0,
        "saved": row["saved"] or 0,
        "skipped": row["skipped"] or 0,
        "avg_match_score": round(row["avg_score"] or 0, 1),
        "total_runs": runs[0],
        "last_run": runs[1],
    }


def get_pending_applications(min_score: int = 70) -> list[dict]:
    """Return saved/notified jobs not yet applied for follow-up reminders."""
    with _db() as conn:
        rows = conn.execute("""
            SELECT * FROM jobs
            WHERE applied = 0 AND skipped = 0
              AND match_score >= ?
              AND notified_at IS NOT NULL
            ORDER BY match_score DESC
            LIMIT 10
        """, (min_score,)).fetchall()
    return [dict(r) for r in rows]
