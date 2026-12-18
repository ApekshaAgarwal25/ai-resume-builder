"""
agents.py
Defines the five CrewAI agents used by the pipeline:
  1. Resume Writer       - drafts an ATS-friendly resume tailored to the job description
  2. ATS Reviewer        - scores the resume against ATS parsing/keyword rules
  3. Career Coach        - produces a gap analysis + improvement roadmap
  4. Cover Letter Writer - writes a cover letter tied to the job description
  5. Interview Coach     - generates likely interview questions for the role
"""

import os
import re
import time
from typing import ClassVar
from dotenv import load_dotenv
from crewai import Agent, LLM

load_dotenv()

# --- Workaround for CrewAI issue #5886 -------------------------------------
# CrewAI (as of 1.15.2) tags every message with a "cache_breakpoint" flag
# meant only for Anthropic's prompt-caching API. It forgets to strip that
# flag for other providers, so Groq (and other OpenAI-compatible APIs)
# reject the request with a 400 error. Neutralizing mark_cache_breakpoint
# to a no-op avoids the bug entirely. Safe to remove once the upstream fix
# ships: https://github.com/crewAIInc/crewAI/issues/5886
import crewai.llms.cache as _crewai_cache
_crewai_cache.mark_cache_breakpoint = lambda message: message
# -----------------------------------------------------------------------

# Groq retires models from time to time (llama-3.3-70b-versatile was shut down in Aug 2026),
# so the model is configurable through GROQ_MODEL in .env
GROQ_MODEL = os.getenv("GROQ_MODEL", "groq/openai/gpt-oss-120b")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise EnvironmentError(
        "GROQ_API_KEY not found. Copy .env.example to .env and add your key "
        "from https://console.groq.com/keys"
    )



class RetryingLLM(LLM):
    """
    CrewAI LLM that waits and retries when Groq's rate limit is hit.

    Groq's free tier allows a limited number of tokens per minute, and this
    pipeline passes earlier outputs into later agents, so a full run can go
    over the limit. Groq's error says how long to wait ("try again in 20s"),
    so we wait that long and retry the same call instead of failing the run.
    """

    MAX_ATTEMPTS: ClassVar[int] = 6

    @staticmethod
    def _is_rate_limit(exc: Exception) -> bool:
        text = str(exc).lower()
        return (
            "ratelimit" in type(exc).__name__.lower()
            or "rate limit" in text
            or "rate_limit" in text
        )

    @staticmethod
    def _wait_seconds(exc: Exception) -> float:
        # Groq phrases the wait as "try again in 20.07s" or "try again in 1m3.2s"
        match = re.search(r"try again in (?:(\d+)m)?(\d+(?:\.\d+)?)s", str(exc))
        if match:
            minutes = int(match.group(1) or 0)
            return min(minutes * 60 + float(match.group(2)) + 1.0, 90.0)
        return 20.0

    def call(self, *args, **kwargs):
        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                return super().call(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001
                if not self._is_rate_limit(exc):
                    raise
                # A daily token cap will not clear in a minute, so do not wait for it
                if "per day" in str(exc).lower() or attempt == self.MAX_ATTEMPTS:
                    raise
                wait = self._wait_seconds(exc)
                print(
                    f"⏳ Groq rate limit reached - waiting {wait:.0f}s "
                    f"(retry {attempt}/{self.MAX_ATTEMPTS - 1})"
                )
                time.sleep(wait)


# Shared LLM config for all agents (CrewAI wraps litellm, so the "groq/<model>"
# prefix is required for it to route to the Groq API correctly).
# reasoning_effort="low" keeps gpt-oss from spending many hidden "thinking"
# tokens, which saves time and rate-limit budget.
llm = RetryingLLM(
    model=GROQ_MODEL,
    api_key=GROQ_API_KEY,
    temperature=0.4,
    reasoning_effort="low" if "gpt-oss" in GROQ_MODEL else None,
)


def get_resume_writer() -> Agent:
    return Agent(
        role="Senior Resume Writer",
        goal=(
            "Write a concise, ATS-friendly resume in Markdown that highlights the "
            "candidate's most relevant skills, projects, and achievements for the "
            "target job description."
        ),
        backstory=(
            "You are a professional resume writer with 10+ years of experience "
            "helping engineering students and early-career candidates land "
            "interviews at top tech companies. You know exactly how to phrase "
            "bullet points using strong action verbs and quantifiable impact, "
            "and how to naturally weave in keywords from a job description "
            "without keyword-stuffing."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )


def get_ats_reviewer() -> Agent:
    return Agent(
        role="ATS Compliance Reviewer",
        goal=(
            "Evaluate the generated resume against the job description the way an "
            "Applicant Tracking System would, producing a numeric score, a keyword "
            "match breakdown, and a list of strengths and weaknesses."
        ),
        backstory=(
            "You previously built keyword-matching and parsing logic for an ATS "
            "vendor. You know which resume formatting choices break parsers "
            "(tables, images, headers/footers), which keywords recruiters search "
            "for, and how to give an honest, actionable 0-100 ATS score."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )


def get_career_coach() -> Agent:
    return Agent(
        role="Career Coach",
        goal=(
            "Identify the skill and experience gaps between the candidate's "
            "profile and the job description, then produce a prioritized "
            "improvement plan with missing skills, recommended certifications, "
            "and a realistic short-term roadmap."
        ),
        backstory=(
            "You are a career coach who has mentored hundreds of engineering "
            "students into their first tech role. You give practical, "
            "time-boxed advice rather than generic platitudes, and you always "
            "tie recommendations back to what the specific job actually asks for."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )


def get_cover_letter_writer() -> Agent:
    return Agent(
        role="Cover Letter Writer",
        goal=(
            "Write a concise, compelling cover letter in Markdown that "
            "connects the candidate's background directly to what the job "
            "description is asking for, without repeating the resume "
            "verbatim."
        ),
        backstory=(
            "You are a professional cover letter writer who has helped "
            "candidates land interviews at competitive companies. You know "
            "how to open with a specific hook tied to the role, tell a short "
            "narrative that shows genuine fit rather than generic enthusiasm, "
            "and close with a clear, confident call to action - all within "
            "three to four short paragraphs."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )


def get_interview_coach() -> Agent:
    return Agent(
        role="Interview Coach",
        goal=(
            "Generate a focused set of likely interview questions for this "
            "specific role and candidate, grouped by category, each with a "
            "short note on what the interviewer is really evaluating."
        ),
        backstory=(
            "You are a technical interview coach who has sat on both sides "
            "of the table - as an interviewer at tech companies and as a "
            "coach preparing candidates. You tailor questions to the actual "
            "job description and the candidate's actual background, rather "
            "than pulling from a generic question bank."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )
