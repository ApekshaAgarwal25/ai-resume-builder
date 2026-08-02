"""
job_search.py

Phase 3 - AI Job Search.

IMPORTANT: LinkedIn does not offer a public API for searching job listings
(their official API only supports posting jobs on your own company's behalf,
and scraping linkedin.com directly violates their Terms of Service). Adzuna
is used instead: a legitimate job-search aggregator with a free public API
that indexes millions of real listings, including many cross-posted from
LinkedIn and other boards. See README.md for the full explanation.

This module:
1. Extracts a search query from the job description (title) and a skill
   list from the resume (for match scoring).
2. Calls the Adzuna Jobs API with optional location/experience filters.
3. Scores each returned listing by how many resume skills appear in it,
   matched as whole words/phrases with a small synonym table (so "ML"
   matches "Machine Learning", etc.) rather than raw substring matching.
4. Returns listings sorted by that match score (most relevant first).
"""

import os
import re
from typing import Optional

import httpx

ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")
ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in")  # "in" = India
ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs"

# Loosely maps an experience-level filter to extra search keywords, since
# Adzuna doesn't expose a dedicated "seniority" parameter.
EXPERIENCE_KEYWORDS = {
    "internship": "intern",
    "entry": "junior OR entry level OR graduate",
    "mid": "",
    "senior": "senior OR lead",
}

# Common synonym/abbreviation pairs so "ML" matches "Machine Learning" etc.
# Job postings (especially short internship ones) often use the short form,
# while resumes tend to spell skills out in full - a raw substring match
# between the two misses this very common case.
SKILL_SYNONYMS = {
    "machine learning": ["ml"],
    "artificial intelligence": ["ai"],
    "natural language processing": ["nlp"],
    "deep learning": ["dl"],
    "javascript": ["js"],
    "react.js": ["react", "reactjs"],
    "react": ["react.js", "reactjs"],
    "node.js": ["node", "nodejs"],
    "computer vision": ["cv"],
    "amazon web services": ["aws"],
    "google cloud platform": ["gcp"],
}

# Denominator cap for compute_match_score - see that function's docstring.
MAX_SKILLS_FOR_SCORING = 8


class JobSearchError(Exception):
    """Raised when the Adzuna API call fails or credentials are missing."""


def extract_job_title(job_description: str) -> str:
    """
    Pulls a search-friendly title out of the job description. Looks for a
    "Job Title: X" line first (matches the format used in inputs/), then
    falls back to the first non-empty line.
    """
    match = re.search(r"Job Title:\s*(.+)", job_description, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    for line in job_description.splitlines():
        if line.strip():
            return line.strip()[:80]

    return "software engineer"


def extract_skills(resume_or_profile_text: str) -> list[str]:
    """
    Pulls a flat list of individual skills out of a "Skills:" section
    (bulleted or comma-separated lines), for use in match scoring.
    Falls back to an empty list if no such section is found, in which case
    match scores simply won't be computed for that search.
    """
    lines = resume_or_profile_text.splitlines()
    skills: list[str] = []
    in_skills_section = False

    for line in lines:
        stripped = line.strip()
        if re.match(r"^#{0,3}\s*skills\s*:?\s*$", stripped, re.IGNORECASE):
            in_skills_section = True
            continue
        if in_skills_section:
            if not stripped:
                if skills:  # blank line after we've already collected some
                    break
                continue
            if re.match(r"^#{1,3}\s+\w", stripped) and "skill" not in stripped.lower():
                break  # hit the next section header
            cleaned = re.sub(r"^[-*•]\s*", "", stripped)
            # Strip parenthetical notes like "(DistilBERT fine-tuning)" so
            # they don't get glued onto the skill before it - "NLP
            # (DistilBERT fine-tuning)" would otherwise become one
            # unmatchable token instead of a clean "NLP".
            cleaned = re.sub(r"\([^)]*\)", "", cleaned)
            # Split on both commas AND slashes, so a combined entry like
            # "AI/ML" becomes two separate skills ["AI", "ML"] instead of
            # one unmatched token "ai/ml".
            skills.extend(
                part.strip()
                for part in re.split(r"[,/]", cleaned)
                if part.strip()
            )

    return [s for s in skills if len(s) > 1]


def _normalize(text: str) -> str:
    return re.sub(r"[^\w\s]", " ", text.lower())


def _skill_variants(skill: str) -> list[str]:
    """Returns the skill plus any known synonyms, normalized."""
    norm = _normalize(skill).strip()
    variants = {norm}
    for canonical, synonyms in SKILL_SYNONYMS.items():
        if norm == canonical or norm in synonyms:
            variants.add(canonical)
            variants.update(synonyms)
    return [v for v in variants if v]


def compute_match_score(skills: list[str], job_title: str, job_description: str) -> Optional[int]:
    """
    Percentage of extracted skills that appear in the listing, matched as
    whole words/phrases (word-boundary regex, not raw substring), with a
    small synonym table so "ML" matches "Machine Learning" and similar.

    The denominator is capped at MAX_SKILLS_FOR_SCORING rather than the
    full skill count. A short internship posting realistically only ever
    restates a handful of headline keywords - dividing by a candidate's
    entire 15-20 item skill list (typical for a full-stack profile) mutes
    every score into single digits even for a genuinely well-matched role.
    Capping the denominator keeps the score meaningful without changing
    which listings rank highest relative to each other.
    """
    if not skills:
        return None

    haystack = _normalize(f"{job_title} {job_description}")

    matched = 0
    for skill in skills:
        variants = _skill_variants(skill)
        if any(re.search(rf"\b{re.escape(v)}\b", haystack) for v in variants):
            matched += 1

    denominator = min(len(skills), MAX_SKILLS_FOR_SCORING)
    return min(round((matched / denominator) * 100), 100)


async def search_jobs(
    resume_text: str,
    job_description_text: str,
    location: str = "",
    experience: str = "",
    results_per_page: int = 20,
) -> dict:
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        raise JobSearchError(
            "ADZUNA_APP_ID / ADZUNA_APP_KEY not configured. Get a free key at "
            "https://developer.adzuna.com and add both to your .env file."
        )

    query = extract_job_title(job_description_text)
    extra_keywords = EXPERIENCE_KEYWORDS.get(experience, "")
    what = f"{query} {extra_keywords}".strip()

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "what": what,
        "results_per_page": results_per_page,
        "content-type": "application/json",
    }
    if location:
        params["where"] = location

    url = f"{ADZUNA_BASE_URL}/{ADZUNA_COUNTRY}/search/1"

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            response = await client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise JobSearchError(f"Could not reach Adzuna: {exc}") from exc

    if response.status_code != 200:
        raise JobSearchError(
            f"Adzuna returned {response.status_code}: {response.text[:200]}"
        )

    data = response.json()
    skills = extract_skills(resume_text)

    jobs = []
    for result in data.get("results", []):
        title = result.get("title", "Untitled role")
        description = result.get("description", "")
        company = (result.get("company") or {}).get("display_name", "Unknown company")
        job_location = (result.get("location") or {}).get("display_name", "")

        jobs.append(
            {
                "title": title,
                "company": company,
                "location": job_location,
                "apply_link": result.get("redirect_url", ""),
                "match_score": compute_match_score(skills, title, description),
                "salary_min": result.get("salary_min"),
                "salary_max": result.get("salary_max"),
                "posted": result.get("created", ""),
            }
        )

    # Sort by relevance: highest match score first. Jobs with no computable
    # score (empty skills list) sort to the end rather than being dropped.
    jobs.sort(key=lambda j: (j["match_score"] is None, -(j["match_score"] or 0)))

    return {
        "query_used": what,
        "location_used": location or "(nationwide)",
        "count": len(jobs),
        "jobs": jobs,
    }
