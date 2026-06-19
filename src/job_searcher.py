"""
Multi-source job searcher.
Sources (in priority order):
  1. JSearch via RapidAPI  – aggregates LinkedIn, Indeed, Glassdoor, etc.
  2. Adzuna API            – free tier, good India coverage
  3. RemoteOK              – free public API, remote jobs
  4. Jobicy                – free public API, remote jobs
"""
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from . import config

log = logging.getLogger(__name__)

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "JobAlertBot/1.0 (+github.com/resume-job-alerts)"})


@dataclass
class Job:
    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    source: str
    posted_at: Optional[datetime] = None
    salary: Optional[str] = None
    employment_type: Optional[str] = None
    is_remote: bool = False
    match_score: int = 0
    match_reason: str = ""
    matching_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)


def search_all_sources(keywords: list[str], locations: list[str]) -> list[Job]:
    """Aggregate jobs from all configured sources, deduplicated by URL."""
    all_jobs: list[Job] = []
    seen_urls: set[str] = set()
    cutoff = datetime.now(timezone.utc) - timedelta(days=config.JOBS_POSTED_WITHIN_DAYS)

    sources = [
        ("JSearch", _search_jsearch),
        ("Adzuna", _search_adzuna),
        ("RemoteOK", _search_remoteok),
        ("Jobicy", _search_jobicy),
    ]

    for name, fn in sources:
        try:
            jobs = fn(keywords, locations)
            before = len(all_jobs)
            for job in jobs:
                if job.url in seen_urls:
                    continue
                if job.posted_at and job.posted_at < cutoff:
                    continue
                seen_urls.add(job.url)
                all_jobs.append(job)
            log.info("%s: +%d jobs (total %d)", name, len(all_jobs) - before, len(all_jobs))
        except Exception as exc:
            log.warning("Source %s failed: %s", name, exc)

        if len(all_jobs) >= config.MAX_JOBS_PER_RUN:
            break

    return all_jobs[:config.MAX_JOBS_PER_RUN]


# ── JSearch (RapidAPI) ──────────────────────────────────────────

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
def _search_jsearch(keywords: list[str], locations: list[str]) -> list[Job]:
    if not config.JSEARCH_RAPIDAPI_KEY:
        return []

    jobs = []
    for keyword in keywords[:2]:
        for location in locations[:2]:
            query = f"{keyword} in {location}" if location.lower() != "remote" else f"{keyword} remote"
            resp = SESSION.get(
                "https://jsearch.p.rapidapi.com/search",
                headers={
                    "X-RapidAPI-Key": config.JSEARCH_RAPIDAPI_KEY,
                    "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
                },
                params={
                    "query": query,
                    "num_pages": "1",
                    "date_posted": "today" if config.JOBS_POSTED_WITHIN_DAYS <= 1 else "3days",
                    "remote_jobs_only": "true" if location.lower() == "remote" else "false",
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])
            for item in data:
                posted_at = None
                ts = item.get("job_posted_at_timestamp")
                if ts:
                    posted_at = datetime.fromtimestamp(ts, tz=timezone.utc)

                jobs.append(Job(
                    id=f"jsearch_{item.get('job_id', '')}",
                    title=item.get("job_title", ""),
                    company=item.get("employer_name", ""),
                    location=item.get("job_city") or item.get("job_country") or location,
                    description=(item.get("job_description") or "")[:2000],
                    url=item.get("job_apply_link") or item.get("job_google_link") or "",
                    source="JSearch",
                    posted_at=posted_at,
                    salary=_fmt_salary_jsearch(item),
                    employment_type=item.get("job_employment_type"),
                    is_remote=item.get("job_is_remote", False),
                ))
            time.sleep(0.5)
    return jobs


def _fmt_salary_jsearch(item: dict) -> Optional[str]:
    mn = item.get("job_min_salary")
    mx = item.get("job_max_salary")
    period = item.get("job_salary_period", "").capitalize()
    if mn and mx:
        return f"₹{int(mn):,}–₹{int(mx):,} {period}"
    if mn:
        return f"From ₹{int(mn):,} {period}"
    return None


# ── Adzuna ───────────────────────────────────────────────────────

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
def _search_adzuna(keywords: list[str], locations: list[str]) -> list[Job]:
    if not config.ADZUNA_APP_ID or not config.ADZUNA_APP_KEY:
        return []

    country = config.ADZUNA_COUNTRY
    jobs = []

    for keyword in keywords[:3]:
        for location in locations[:2]:
            params = {
                "app_id": config.ADZUNA_APP_ID,
                "app_key": config.ADZUNA_APP_KEY,
                "results_per_page": 10,
                "what": keyword,
                "max_days_old": config.JOBS_POSTED_WITHIN_DAYS,
                "content-type": "application/json",
            }
            if location.lower() != "remote":
                params["where"] = location

            resp = SESSION.get(
                f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                params=params,
                timeout=15,
            )
            resp.raise_for_status()

            for item in resp.json().get("results", []):
                created = item.get("created")
                posted_at = None
                if created:
                    try:
                        posted_at = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    except ValueError:
                        pass

                salary = None
                sal_min = item.get("salary_min")
                sal_max = item.get("salary_max")
                if sal_min and sal_max:
                    salary = f"₹{int(sal_min):,}–₹{int(sal_max):,}"

                jobs.append(Job(
                    id=f"adzuna_{item.get('id', '')}",
                    title=item.get("title", ""),
                    company=item.get("company", {}).get("display_name", ""),
                    location=item.get("location", {}).get("display_name", location),
                    description=(item.get("description") or "")[:2000],
                    url=item.get("redirect_url") or "",
                    source="Adzuna",
                    posted_at=posted_at,
                    salary=salary,
                    employment_type=item.get("contract_time"),
                    is_remote="remote" in (item.get("title", "") + item.get("description", "")).lower(),
                ))
            time.sleep(0.3)
    return jobs


# ── RemoteOK ─────────────────────────────────────────────────────

def _search_remoteok(keywords: list[str], locations: list[str]) -> list[Job]:
    resp = SESSION.get("https://remoteok.com/api", timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, list) and data and isinstance(data[0], dict) and "legal" in data[0]:
        data = data[1:]  # Skip legal notice

    cutoff = datetime.now(timezone.utc) - timedelta(days=config.JOBS_POSTED_WITHIN_DAYS)
    kw_lower = [k.lower() for k in keywords]
    jobs = []

    for item in data:
        title = item.get("position", "")
        tags_str = " ".join(item.get("tags") or []).lower()
        if not any(kw in title.lower() or kw in tags_str for kw in kw_lower):
            continue

        posted_at = None
        epoch = item.get("epoch")
        if epoch:
            posted_at = datetime.fromtimestamp(epoch, tz=timezone.utc)
            if posted_at < cutoff:
                continue

        jobs.append(Job(
            id=f"remoteok_{item.get('id', '')}",
            title=title,
            company=item.get("company", ""),
            location="Remote",
            description=(item.get("description") or "")[:2000],
            url=item.get("url") or "",
            source="RemoteOK",
            posted_at=posted_at,
            salary=item.get("salary") or None,
            employment_type="full-time",
            is_remote=True,
        ))

    return jobs[:20]


# ── Jobicy ───────────────────────────────────────────────────────

def _search_jobicy(keywords: list[str], locations: list[str]) -> list[Job]:
    jobs = []
    for keyword in keywords[:2]:
        try:
            resp = SESSION.get(
                "https://jobicy.com/api/v2/remote-jobs",
                params={"count": 20, "tag": keyword.replace(" ", "+")},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            cutoff = datetime.now(timezone.utc) - timedelta(days=config.JOBS_POSTED_WITHIN_DAYS)

            for item in (data.get("jobs") or []):
                pub_date = item.get("pubDate")
                posted_at = None
                if pub_date:
                    try:
                        posted_at = datetime.strptime(pub_date, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                    except ValueError:
                        pass
                    if posted_at and posted_at < cutoff:
                        continue

                jobs.append(Job(
                    id=f"jobicy_{item.get('id', '')}",
                    title=item.get("jobTitle", ""),
                    company=item.get("companyName", ""),
                    location=item.get("jobGeo") or "Remote",
                    description=(item.get("jobDescription") or "")[:2000],
                    url=item.get("url") or "",
                    source="Jobicy",
                    posted_at=posted_at,
                    salary=item.get("annualSalaryMin") and
                           f"${item['annualSalaryMin']:,}–${item.get('annualSalaryMax', '?'):,}",
                    employment_type=item.get("jobType"),
                    is_remote=True,
                ))
        except Exception as exc:
            log.warning("Jobicy keyword=%s failed: %s", keyword, exc)
    return jobs
