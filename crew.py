"""
crew.py

Assembles the three agents and three tasks into a sequential CrewAI Crew and
exposes a single run_crew() function that main.py (and later the FastAPI
endpoint in Phase 2) can call.
"""

from crewai import Crew, Process

from agents import (
    get_resume_writer,
    get_ats_reviewer,
    get_career_coach,
    get_cover_letter_writer,
    get_interview_coach,
)
from tasks import (
    get_resume_task,
    get_ats_task,
    get_standalone_ats_task,
    get_improvement_task,
    get_cover_letter_task,
    get_interview_questions_task,
)


def run_crew(student_profile: str, job_description: str) -> dict:
    """
    Runs the full pipeline: resume generation -> ATS review ->
    improvement plan -> cover letter -> interview questions. Returns a dict
    with all five raw outputs so callers (CLI or API) can use them without
    re-reading files from disk.
    """
    resume_writer = get_resume_writer()
    ats_reviewer = get_ats_reviewer()
    career_coach = get_career_coach()
    cover_letter_writer = get_cover_letter_writer()
    interview_coach = get_interview_coach()

    resume_task = get_resume_task(resume_writer, student_profile, job_description)
    ats_task = get_ats_task(ats_reviewer, job_description, context_tasks=[resume_task])
    improvement_task = get_improvement_task(
        career_coach, job_description, context_tasks=[resume_task, ats_task]
    )
    cover_letter_task = get_cover_letter_task(
        cover_letter_writer, job_description, context_tasks=[resume_task]
    )
    interview_questions_task = get_interview_questions_task(
        interview_coach, job_description, context_tasks=[resume_task]
    )

    crew = Crew(
        agents=[
            resume_writer,
            ats_reviewer,
            career_coach,
            cover_letter_writer,
            interview_coach,
        ],
        tasks=[
            resume_task,
            ats_task,
            improvement_task,
            cover_letter_task,
            interview_questions_task,
        ],
        process=Process.sequential,
        verbose=True,
    )

    crew.kickoff()

    return {
        "resume": resume_task.output.raw if resume_task.output else "",
        "ats_report": ats_task.output.raw if ats_task.output else "",
        "improvement_plan": improvement_task.output.raw if improvement_task.output else "",
        "cover_letter": cover_letter_task.output.raw if cover_letter_task.output else "",
        "interview_questions": (
            interview_questions_task.output.raw if interview_questions_task.output else ""
        ),
    }


def run_score_only_crew(resume_text: str, job_description: str = "") -> dict:
    """
    Scores an already-written resume against a job description, without
    generating a new resume first. Runs only the ATS Reviewer agent - much
    faster than the full 5-agent pipeline (one LLM call, not five).

    job_description is optional: if omitted, the resume is scored against
    general ATS best practices instead of one specific job's keywords.
    """
    ats_reviewer = get_ats_reviewer()
    ats_task = get_standalone_ats_task(ats_reviewer, resume_text, job_description)

    crew = Crew(
        agents=[ats_reviewer],
        tasks=[ats_task],
        process=Process.sequential,
        verbose=True,
    )
    crew.kickoff()

    return {
        "ats_report": ats_task.output.raw if ats_task.output else "",
    }
