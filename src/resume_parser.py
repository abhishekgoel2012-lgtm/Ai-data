"""
Parse a resume (PDF / DOCX / TXT) and extract a structured profile.
The profile is cached to disk so we don't re-parse on every run.
"""
import json
import logging
from pathlib import Path

from . import config

log = logging.getLogger(__name__)


def _read_pdf(path: Path) -> str:
    import pdfplumber
    text = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text.append(t)
    return "\n".join(text)


def _read_docx(path: Path) -> str:
    from docx import Document
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _read_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def extract_raw_text(resume_path: Path) -> str:
    suffix = resume_path.suffix.lower()
    if suffix == ".pdf":
        return _read_pdf(resume_path)
    if suffix in (".docx", ".doc"):
        return _read_docx(resume_path)
    return _read_txt(resume_path)


def parse_resume(force_refresh: bool = False) -> dict:
    """
    Return structured resume profile dict. Uses cached version unless
    force_refresh=True or the resume file is newer than the cache.
    """
    cache = config.RESUME_CACHE_PATH
    resume_path = config.RESUME_PATH

    if not resume_path.exists():
        raise FileNotFoundError(
            f"Resume not found at {resume_path}. "
            "Place your resume file there and set RESUME_PATH in .env"
        )

    # Return cache if still fresh
    if not force_refresh and cache.exists():
        cache_mtime = cache.stat().st_mtime
        resume_mtime = resume_path.stat().st_mtime
        if cache_mtime >= resume_mtime:
            try:
                profile = json.loads(cache.read_text())
                log.info("Loaded resume profile from cache.")
                return profile
            except json.JSONDecodeError:
                pass

    log.info("Parsing resume: %s", resume_path)
    raw_text = extract_raw_text(resume_path)

    profile = _ai_extract_profile(raw_text)
    profile["raw_text"] = raw_text[:3000]  # Keep first 3k chars for matching

    cache.write_text(json.dumps(profile, indent=2, ensure_ascii=False))
    log.info("Resume parsed. Name=%s, Title=%s", profile.get("name"), profile.get("current_title"))
    return profile


def _ai_extract_profile(raw_text: str) -> dict:
    """Use Claude to extract structured profile from raw resume text."""
    import anthropic

    if not config.ANTHROPIC_API_KEY:
        log.warning("No ANTHROPIC_API_KEY – using basic regex extraction.")
        return _basic_extract(raw_text)

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    prompt = f"""Extract the following information from this resume text and return a JSON object:
{{
  "name": "Full name",
  "email": "Email address or null",
  "phone": "Phone or null",
  "current_title": "Most recent or target job title",
  "years_experience": "Number (integer) of total years experience",
  "skills": ["List of technical and soft skills"],
  "programming_languages": ["Languages they know"],
  "frameworks": ["Frameworks, libraries"],
  "tools": ["DevOps, cloud, databases, tools"],
  "education": "Highest degree + institution",
  "industries": ["Industries they've worked in"],
  "employment_type_preference": ["full-time", "contract", "remote", "hybrid", etc.],
  "summary": "2-sentence professional summary"
}}

Return ONLY valid JSON, no markdown or explanation.

RESUME TEXT:
{raw_text[:6000]}"""

    try:
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        text = message.content[0].text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except Exception as exc:
        log.warning("AI extraction failed (%s), falling back to basic.", exc)
        return _basic_extract(raw_text)


def _basic_extract(raw_text: str) -> dict:
    """Minimal regex-based extraction fallback."""
    import re

    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]

    skills_keywords = [
        "Python", "Java", "JavaScript", "TypeScript", "React", "Node.js",
        "Django", "Flask", "FastAPI", "Spring", "Docker", "Kubernetes",
        "AWS", "GCP", "Azure", "SQL", "PostgreSQL", "MongoDB", "Redis",
        "Git", "Linux", "REST", "GraphQL", "Machine Learning", "AI",
    ]
    found_skills = [s for s in skills_keywords if s.lower() in raw_text.lower()]

    email_match = re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", raw_text)
    phone_match = re.search(r"[\+]?[\d\s\-\(\)]{10,15}", raw_text)

    return {
        "name": lines[0] if lines else "Unknown",
        "email": email_match.group() if email_match else None,
        "phone": phone_match.group().strip() if phone_match else None,
        "current_title": "Software Engineer",
        "years_experience": 0,
        "skills": found_skills,
        "programming_languages": [],
        "frameworks": [],
        "tools": [],
        "education": "",
        "industries": [],
        "employment_type_preference": ["full-time"],
        "summary": raw_text[:200],
    }
