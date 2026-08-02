"""
tasks.py

Defines the CrewAI tasks that drive Phase 1's three outputs:
resume.md, ats_report.md, improvement_plan.md

Each task is bound to the agent responsible for it in crew.py.
"""

from crewai import Task


def get_resume_task(agent, student_profile: str, job_description: str) -> Task:
    return Task(
        description=(
            "Using the STUDENT PROFILE and JOB DESCRIPTION below, write a complete "
            "ATS-friendly resume in clean Markdown.\n\n"
            "Rules:\n"
            "- Use standard section headers: Summary, Skills, Projects, Education, "
            "Certifications.\n"
            "- No tables, no images, no columns - plain Markdown only (ATS parsers "
            "choke on layout tricks).\n"
            "- Rewrite project bullet points to start with strong action verbs and "
            "include quantifiable impact where possible.\n"
            "- Naturally incorporate relevant keywords from the job description "
            "into the Skills and Projects sections.\n"
            "- Keep it to roughly one page worth of content.\n\n"
            f"STUDENT PROFILE:\n{student_profile}\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        ),
        expected_output=(
            "A complete resume in Markdown format with Summary, Skills, Projects, "
            "Education, and Certifications sections."
        ),
        agent=agent,
        output_file="output/resume.md",
    )


def get_ats_task(agent, job_description: str, context_tasks: list) -> Task:
    return Task(
        description=(
            "Review the resume produced by the Resume Writer against the JOB "
            "DESCRIPTION below as if you were an Applicant Tracking System.\n\n"
            "Produce a Markdown report containing:\n"
            "1. An overall ATS Score out of 100.\n"
            "2. A keyword match table: keyword from the JD, present in resume "
            "(yes/no).\n"
            "3. A list of Strengths (3-5 bullet points).\n"
            "4. A list of Weaknesses (3-5 bullet points).\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        ),
        expected_output=(
            "A Markdown ATS report with a numeric score, keyword match table, "
            "strengths, and weaknesses."
        ),
        agent=agent,
        context=context_tasks,
        output_file="output/ats_report.md",
    )


def get_standalone_ats_task(agent, resume_text: str, job_description: str = "") -> Task:
    """
    Same purpose as get_ats_task, but takes an already-written resume directly
    instead of pulling it from a prior CrewAI task's context. Used by
    /score-resume, which skips the Resume Writer entirely.

    job_description is optional here (unlike get_resume_task, which always
    needs one to tailor toward). If empty, the resume is reviewed against
    general ATS best practices instead of one specific job's keywords.
    """
    if job_description.strip():
        jd_section = f"JOB DESCRIPTION:\n{job_description}"
        instructions = (
            "Review the RESUME below against the JOB DESCRIPTION as if you "
            "were an Applicant Tracking System.\n\n"
            "Produce a Markdown report containing:\n"
            "1. An overall ATS Score out of 100.\n"
            "2. A keyword match table: keyword from the JD, present in resume "
            "(yes/no).\n"
            "3. A list of Strengths (3-5 bullet points).\n"
            "4. A list of Weaknesses (3-5 bullet points).\n\n"
        )
    else:
        jd_section = "No specific job description was provided."
        instructions = (
            "Review the RESUME below against general ATS best practices - "
            "formatting, standard section headers, action verbs, quantifiable "
            "impact, and common parsing pitfalls (tables, images, columns).\n\n"
            "Produce a Markdown report containing:\n"
            "1. An overall ATS Score out of 100.\n"
            "2. A formatting/parsing check (things that could break an ATS "
            "parser, if any).\n"
            "3. A list of Strengths (3-5 bullet points).\n"
            "4. A list of Weaknesses (3-5 bullet points).\n\n"
        )

    return Task(
        description=f"{instructions}RESUME:\n{resume_text}\n\n{jd_section}",
        expected_output=(
            "A Markdown ATS report with a numeric score, strengths, and "
            "weaknesses."
        ),
        agent=agent,
    )


def get_improvement_task(agent, job_description: str, context_tasks: list) -> Task:
    return Task(
        description=(
            "Based on the resume and the ATS report already produced, compare the "
            "candidate against the JOB DESCRIPTION below and write an improvement "
            "plan in Markdown containing:\n"
            "1. Missing Skills - skills the JD wants that the resume doesn't show.\n"
            "2. Recommended Certifications - 2-4 specific, realistic certifications "
            "or courses.\n"
            "3. 30/60/90-Day Roadmap - concrete, time-boxed actions the candidate "
            "can take to close the gaps.\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        ),
        expected_output=(
            "A Markdown improvement plan with Missing Skills, Recommended "
            "Certifications, and a 30/60/90-day roadmap."
        ),
        agent=agent,
        context=context_tasks,
        output_file="output/improvement_plan.md",
    )


def get_cover_letter_task(agent, job_description: str, context_tasks: list) -> Task:
    return Task(
        description=(
            "Using the resume already produced and the JOB DESCRIPTION below, "
            "write a cover letter in Markdown.\n\n"
            "Rules:\n"
            "- Three to four short paragraphs, no more.\n"
            "- Open with a specific hook tied to this exact role or company, "
            "not a generic 'I am writing to apply for...' opener.\n"
            "- Connect 2-3 concrete pieces of the candidate's background to "
            "what the job actually asks for - don't just restate the resume.\n"
            "- Close with a confident, specific call to action.\n"
            "- Do not invent facts, companies, or experience not present in "
            "the resume.\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        ),
        expected_output="A complete cover letter in Markdown, three to four paragraphs.",
        agent=agent,
        context=context_tasks,
        output_file="output/cover_letter.md",
    )


def get_interview_questions_task(agent, job_description: str, context_tasks: list) -> Task:
    return Task(
        description=(
            "Using the resume already produced and the JOB DESCRIPTION below, "
            "generate 10-12 likely interview questions in Markdown, grouped "
            "under headings such as 'Technical', 'Behavioral', and "
            "'Role-Specific'.\n\n"
            "For each question, add one short italicized line underneath "
            "explaining what the interviewer is really evaluating.\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        ),
        expected_output=(
            "A Markdown list of 10-12 interview questions grouped by category, "
            "each with a one-line note on what it evaluates."
        ),
        agent=agent,
        context=context_tasks,
        output_file="output/interview_questions.md",
    )
