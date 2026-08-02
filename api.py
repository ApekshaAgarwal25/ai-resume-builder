"""
api.py
Phase 2 backend entry point.

Exposes POST /generate-resume, which accepts the student profile and job
description as uploaded .txt files, runs the same CrewAI pipeline used by
main.py (Phase 1), and returns the resume, ATS report, and improvement plan
as JSON for the React frontend to render.

Run with:
    uvicorn api:app --reload --port 8000
"""

import io
import os
import re
from typing import Optional

import pdfplumber
from docx import Document as DocxDocument
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from crew import run_crew
from crew import run_crew, run_score_only_crew
from export_document import markdown_to_docx_bytes, markdown_to_pdf_bytes
from job_search import JobSearchError, search_jobs

app = FastAPI(title="AI Resume Builder API", version="1.0.0")

# Vite's default dev server runs on 5173. Both localhost and 127.0.0.1 are
# included since browsers treat them as distinct origins.
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateResumeResponse(BaseModel):
    resume: str
    ats_report: str
    improvement_plan: str
    cover_letter: str
    interview_questions: str
    ats_score: Optional[int] = None

class ScoreResumeResponse(BaseModel):
    ats_report: str
    ats_score: Optional[int] = None


class JobSearchRequest(BaseModel):
    resume_text: str
    job_description_text: str
    location: str = ""
    experience: str = ""  # "internship" | "entry" | "mid" | "senior"


class ExportRequest(BaseModel):
    content: str
    title: str = "Document"
    format: str  # "pdf" | "docx"


def extract_ats_score(ats_report: str) -> Optional[int]:
    """
    Best-effort extraction of the numeric ATS score (0-100) from the ATS
    Reviewer agent's Markdown output, so the frontend can render the score
    gauge without needing the LLM to return separately structured data.
    Returns None if no confident match is found (frontend just hides the gauge).
    """
    patterns = [
        r"(?:ATS\s*Score|Score)[:\s]*\**\s*(\d{1,3})\s*/\s*100",
        r"(?:ATS\s*Score|Score)[:\s]*\**\s*(\d{1,3})\**\s*(?:out of\s*100)?",
    ]
    for pattern in patterns:
        match = re.search(pattern, ats_report, re.IGNORECASE)
        if match:
            score = int(match.group(1))
            if 0 <= score <= 100:
                return score
    return None


SUPPORTED_EXTENSIONS = (".txt", ".pdf", ".docx")


def _extract_pdf_text(raw: bytes) -> str:
    text_parts = []
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_docx_text(raw: bytes) -> str:
    doc = DocxDocument(io.BytesIO(raw))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


async def read_upload_as_text(upload: UploadFile, field_name: str) -> str:
    filename = upload.filename.lower()
    if not filename.endswith(SUPPORTED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=(
                f"{field_name} must be a .txt, .pdf, or .docx file "
                f"(got '{upload.filename}')."
            ),
        )

    raw = await upload.read()

    try:
        if filename.endswith(".pdf"):
            text = await run_in_threadpool(_extract_pdf_text, raw)
        elif filename.endswith(".docx"):
            text = await run_in_threadpool(_extract_docx_text, raw)
        else:
            text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} must be UTF-8 encoded text.",
        )
    except Exception as exc:  # noqa: BLE001 - surface a clean 400 to the frontend
        raise HTTPException(
            status_code=400,
            detail=f"Couldn't read {field_name} ('{upload.filename}'): {exc}",
        ) from exc

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} appears to be empty or unreadable.",
        )
    return text


@app.get("/health")
async def health():
    return {"status": "ok", "groq_key_configured": bool(os.getenv("GROQ_API_KEY"))}


@app.post("/generate-resume", response_model=GenerateResumeResponse)
async def generate_resume(
    student_profile: UploadFile = File(...),
    job_description: UploadFile = File(...),
):
    profile_text = await read_upload_as_text(student_profile, "Student profile")
    jd_text = await read_upload_as_text(job_description, "Job description")

    try:
        # run_crew() calls CrewAI's synchronous kickoff(), which refuses to
        # run directly inside FastAPI's already-running event loop. Pushing
        # it to a worker thread sidesteps that without touching crew.py,
        # so the CLI (main.py) keeps working unchanged.
        results = await run_in_threadpool(run_crew, profile_text, jd_text)
    except Exception as exc:  # noqa: BLE001 - surface a clean 500 to the frontend
        raise HTTPException(
            status_code=500,
            detail=f"The AI pipeline failed: {exc}",
        ) from exc

    return GenerateResumeResponse(
        resume=results["resume"],
        ats_report=results["ats_report"],
        improvement_plan=results["improvement_plan"],
        cover_letter=results["cover_letter"],
        interview_questions=results["interview_questions"],
        ats_score=extract_ats_score(results["ats_report"]),
    )

@app.post("/score-resume", response_model=ScoreResumeResponse)
async def score_resume(
    resume: UploadFile = File(...),
    job_description: UploadFile = File(...),
):
    """
    Scores an existing resume against a job description without generating
    a new one first — runs only the ATS Reviewer agent, so it's much
    faster than /generate-resume (1 LLM call instead of 5).
    """
    resume_text = await read_upload_as_text(resume, "Resume")
    jd_text = await read_upload_as_text(job_description, "Job description")

    try:
        results = await run_in_threadpool(run_score_only_crew, resume_text, jd_text)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail=f"The AI pipeline failed: {exc}",
        ) from exc

    return ScoreResumeResponse(
        ats_report=results["ats_report"],
        ats_score=extract_ats_score(results["ats_report"]),
    )


@app.post("/search-jobs")
async def search_jobs_endpoint(payload: JobSearchRequest):
    """
    Phase 3 - AI Job Search. See job_search.py for why this calls Adzuna
    rather than LinkedIn directly (LinkedIn has no public search API).
    """
    try:
        return await search_jobs(
            resume_text=payload.resume_text,
            job_description_text=payload.job_description_text,
            location=payload.location,
            experience=payload.experience,
        )
    except JobSearchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/export")
async def export_document(payload: ExportRequest):
    """
    Converts Markdown (resume, cover letter, etc.) into a downloadable PDF
    or DOCX file with real formatting (headings, bullets, bold) rather than
    a raw text dump.
    """
    if payload.format not in ("pdf", "docx"):
        raise HTTPException(status_code=400, detail="format must be 'pdf' or 'docx'.")

    safe_title = re.sub(r"[^\w\- ]", "", payload.title).strip() or "document"

    if payload.format == "pdf":
        file_bytes = await run_in_threadpool(
            markdown_to_pdf_bytes, payload.content, payload.title
        )
        media_type = "application/pdf"
        filename = f"{safe_title}.pdf"
    else:
        file_bytes = await run_in_threadpool(
            markdown_to_docx_bytes, payload.content, payload.title
        )
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{safe_title}.docx"

    return StreamingResponse(
        io.BytesIO(file_bytes),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
