"""
AI-powered job-resume matching using Claude.
Scores each job 0–100 and explains why it's a good or bad fit.
"""
import json
import logging

from . import config
from .job_searcher import Job

log = logging.getLogger(__name__)


def score_jobs(jobs: list[Job], profile: dict) -> list[Job]:
    """
    Annotate each job with match_score, match_reason, matching_skills,
    missing_skills. Returns list sorted by score descending.
    """
    if not config.ANTHROPIC_API_KEY:
        log.warning("No ANTHROPIC_API_KEY – skipping AI scoring, returning all jobs.")
        for job in jobs:
            job.match_score = 50
            job.match_reason = "AI scoring unavailable"
        return sorted(jobs, key=lambda j: j.match_score, reverse=True)

    import anthropic
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    scored = []
    for job in jobs:
        try:
            result = _score_single(client, job, profile)
            job.match_score = result.get("score", 0)
            job.match_reason = result.get("reason", "")
            job.matching_skills = result.get("matching_skills", [])
            job.missing_skills = result.get("missing_skills", [])
        except Exception as exc:
            log.warning("Failed to score job %s: %s", job.id, exc)
            job.match_score = 0
        scored.append(job)

    scored.sort(key=lambda j: j.match_score, reverse=True)
    log.info(
        "Scored %d jobs. Top match: %s (score=%d)",
        len(scored),
        scored[0].title if scored else "N/A",
        scored[0].match_score if scored else 0,
    )
    return scored


def _score_single(client, job: Job, profile: dict) -> dict:
    resume_summary = (
        f"Name: {profile.get('name')}\n"
        f"Title: {profile.get('current_title')}\n"
        f"Experience: {profile.get('years_experience')} years\n"
        f"Skills: {', '.join(profile.get('skills', [])[:30])}\n"
        f"Languages: {', '.join(profile.get('programming_languages', []))}\n"
        f"Frameworks: {', '.join(profile.get('frameworks', []))}\n"
        f"Tools: {', '.join(profile.get('tools', []))}\n"
        f"Summary: {profile.get('summary', '')}"
    )

    job_text = (
        f"Title: {job.title}\n"
        f"Company: {job.company}\n"
        f"Location: {job.location}\n"
        f"Type: {job.employment_type or 'N/A'}\n"
        f"Salary: {job.salary or 'Not specified'}\n"
        f"Description:\n{job.description[:1500]}"
    )

    prompt = f"""You are a career coach. Score how well this candidate's resume matches the job posting.

CANDIDATE RESUME SUMMARY:
{resume_summary}

JOB POSTING:
{job_text}

Respond ONLY with a JSON object (no markdown):
{{
  "score": <integer 0-100, where 100 = perfect match>,
  "reason": "<1-2 sentence explanation of the score>",
  "matching_skills": ["skills the candidate has that match the job"],
  "missing_skills": ["key skills required by the job that the candidate lacks"]
}}

Scoring guide:
- 80-100: Excellent match, candidate should definitely apply
- 60-79: Good match, worth applying with some upskilling
- 40-59: Partial match, possible with explanation in cover letter
- 0-39: Poor match, missing critical requirements"""

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )
    text = message.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def get_skill_trends(jobs: list[Job]) -> dict[str, int]:
    """Count frequency of skills mentioned across all job descriptions."""
    common_skills = [
        "Python", "Java", "JavaScript", "TypeScript", "Go", "Rust", "C++", "C#",
        "React", "Angular", "Vue", "Node.js", "Django", "Flask", "FastAPI", "Spring",
        "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Terraform",
        "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch",
        "Machine Learning", "AI", "LLM", "Data Science", "NLP",
        "REST", "GraphQL", "gRPC", "Kafka", "RabbitMQ",
        "Git", "CI/CD", "Linux", "Microservices", "DevOps",
    ]
    counts: dict[str, int] = {}
    for job in jobs:
        text = (job.title + " " + job.description).lower()
        for skill in common_skills:
            if skill.lower() in text:
                counts[skill] = counts.get(skill, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: x[1], reverse=True))
