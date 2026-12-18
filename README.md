# AI Resume Builder

An AI-powered resume builder that generates ATS-friendly resumes from a student profile and job description, scores them, and suggests improvements — built with CrewAI, FastAPI, and React. Includes live job matching against real listings via the Adzuna API.

![Dashboard](screenshots/dashboard.png)

*Upload a student profile and job description to generate a tailored resume, ATS report, and improvement plan.*

![ATS Score Gauge](screenshots/ats-score.png)

*Resume, ATS report, improvement plan, cover letter, interview prep, and job search — all in one tabbed view with a live ATS compliance score.*

![Job Search Tab](screenshots/job-search.png)

*Generated resume's skills matched against real listings via the Adzuna API, sorted by relevance.*

## Quick Start

```bash
# 1. Clone and enter the project
git clone https://github.com/ApekshaAgarwal25/ai-resume-builder.git
cd ai-resume-builder

# 2. Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux

# 3. Install backend dependencies
pip install -r requirements.txt

# 4. Add your API keys
cp .env.example .env
# open .env and paste your GROQ_API_KEY (free at console.groq.com/keys)
# optionally add ADZUNA_APP_ID + ADZUNA_APP_KEY (free at developer.adzuna.com) for job search

# 5. Start the backend (leave this terminal running)
uvicorn api:app --reload --port 8000

# 6. In a NEW terminal, start the frontend
cd resume-builder-ui
npm install
npm run dev
```

Open **http://localhost:5173** — that's the app. It talks to the FastAPI backend on port 8000 behind the scenes.

## How It Works

Five CrewAI agents run sequentially, each building on earlier agents' output:

| Agent | Role |
|---|---|
| **Resume Writer** | Drafts an ATS-friendly resume in Markdown tailored to the job description |
| **ATS Reviewer** | Scores the resume 0-100, checks keyword match, lists strengths/weaknesses |
| **Career Coach** | Identifies skill gaps and writes a 30/60/90-day improvement roadmap |
| **Cover Letter Writer** | Writes a short cover letter tied to the job description |
| **Interview Coach** | Generates likely interview questions for the role, with what each one tests |

```
Student profile + Job description
            │
            ▼
     Resume Writer  ──► drafts resume.md
            │
            ▼
     ATS Reviewer    ──► scores it, ats_report.md
            │
            ▼
     Career Coach     ──► improvement_plan.md
            │
            ├──► Cover Letter Writer ──► cover_letter.md
            └──► Interview Coach     ──► interview_questions.md
```

The React frontend uploads the two input files, shows a loading state while the agents run (about 1-3 minutes — real LLM calls), then displays all outputs in tabs with an ATS score gauge and per-tab downloads.

## Two Modes: Generate New vs. Score Existing

The UI has a toggle at the top of the Inputs panel:

| Mode | Inputs | What runs | Time |
|---|---|---|---|
| **Generate New** | Student profile + job description (both required) | Full 5-agent pipeline: Resume Writer → ATS Reviewer → Career Coach → Cover Letter Writer → Interview Coach | 1-3 min |
| **Score Existing** | Your resume (required) + job description (optional) | Just the ATS Reviewer agent | 10-20 sec |

**Score Existing** is for when you already have a resume and just want an ATS check:
- With a job description → scored against that specific role's keywords, same report format as Generate New
- Without a job description → scored against general ATS best practices (formatting, structure, action verbs, common parsing pitfalls) instead

In Score Existing mode, only the **ATS Report** and **Job Search** tabs appear — Resume, Improvement Plan, Cover Letter, and Interview Prep are hidden since that mode doesn't generate them.

![Score Existing mode - ATS Report](screenshots/score-existing.png)

*Score Existing mode with no job description provided — general ATS best-practices report, plus a light-mode view of Job Search running with a broad fallback query since no specific role was given.*

![Score Existing mode - Job Search in light mode](screenshots/score-existing-job-search-light.png)

## Features

- 🤖 5-agent CrewAI pipeline: resume generation → ATS scoring → career coaching → cover letter → interview prep
- 📝 **Score an existing resume** — already have a resume? Skip generation and run just the ATS Reviewer agent against it. Job description is optional: score against a specific role, or get a general ATS best-practices check
- 📊 Visual ATS score gauge in the UI
- 💼 Live job search — matches resume skills against real listings via Adzuna, sorted by match score (works in both "Generate New" and "Score Existing" modes)
- 📥 Download outputs as Markdown, or export the resume and cover letter as PDF/DOCX
- ⚡ FastAPI backend with auto-generated Swagger docs at `/docs`
- 🖥️ Also runnable as a pure CLI tool (`python main.py`) without the UI

## Tech Stack

| Layer | Technology |
|---|---|
| Agent orchestration | CrewAI |
| LLM | Groq (`openai/gpt-oss-120b` by default, configurable with `GROQ_MODEL`) |
| Backend API | FastAPI + Uvicorn |
| Frontend | React (Vite) |
| Job search | Adzuna API |

## Why Adzuna Instead of LinkedIn

LinkedIn has no public API for *searching* job listings — their official API only lets a company post jobs on its own behalf. Scraping linkedin.com directly is against their Terms of Service and isn't something this project does.

Instead, this uses **Adzuna** (`developer.adzuna.com`), a legitimate job search aggregator with a free public API, indexing millions of real listings — including many cross-posted from LinkedIn and other boards — across 12 countries, including India. It's a defensible, ToS-respecting substitute that still fulfills the goal of surfacing real job listings relevant to the resume.

**Match scoring** compares extracted resume skills against each listing's title + description using whole-word matching (not raw substrings, to avoid false positives like "ai" inside "contain"), a small synonym table (so "ML" matches "Machine Learning", "AI" matches "Artificial Intelligence", etc.), and splits compound skill entries like "AI/ML" into separate skills before matching. The percentage denominator is capped at 8 skills rather than a candidate's full skill list, since no realistic short job posting restates 15-20 keywords — this keeps scores meaningful without changing how listings rank relative to each other.

## Project Structure

```
ai-resume-builder/
├── main.py                                 # CLI entry point
├── api.py                                  # FastAPI backend (POST /generate-resume, /score-resume)
├── agents.py                               # The five agents and shared LLM config
├── tasks.py                                # Task definitions, incl. standalone ATS task for scoring
├── crew.py                                 # Assembles agents + tasks; run_crew() and run_score_only_crew()
├── job_search.py                           # Adzuna client, skill extraction, match scoring
├── export_document.py                      # PDF/DOCX export
├── requirements.txt
├── .env.example
├── inputs/
│   ├── student_profile.txt
│   └── job_description.txt
├── output/
│   └── (generated .md files, git-ignored)
└── resume-builder-ui/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── pages/
        │   └── Dashboard.jsx
        ├── components/
        │   ├── UploadPanel.jsx
        │   ├── ResultsTabs.jsx
        │   ├── ScoreGauge.jsx
        │   ├── JobSearchTab.jsx
        │   └── LoadingSpinner.jsx
        └── services/
            └── api.js
```

## Environment Variables

| Variable | Required | Where to get it |
|---|---|---|
| `GROQ_API_KEY` | Yes | [console.groq.com/keys](https://console.groq.com/keys) — free |
| `GROQ_MODEL` | No | Defaults to `groq/openai/gpt-oss-120b`; change it if Groq retires a model |
| `ADZUNA_APP_ID` | Only for job search | [developer.adzuna.com](https://developer.adzuna.com) — free |
| `ADZUNA_APP_KEY` | Only for job search | [developer.adzuna.com](https://developer.adzuna.com) — free |
| `ADZUNA_COUNTRY` | Only for job search | e.g. `in` for India |

## Troubleshooting

- **`EnvironmentError: GROQ_API_KEY not found`** → make sure you copied `.env.example` to `.env` (not just edited the example file), and that `.env` sits in the project root, next to `main.py`.
- **`model_not_found` / 404 from Groq** → Groq retires models from time to time. Pick a current one from [console.groq.com/docs/models](https://console.groq.com/docs/models) and set `GROQ_MODEL=groq/<model-id>` in `.env`, then restart `uvicorn`.
- **Groq rate limits** → the free tier caps tokens per minute, and the 5-agent pipeline can go over it. The app handles this automatically: it waits for the time Groq asks for (you will see `Groq rate limit reached - waiting...` in the backend terminal) and retries, so a run can take 1-3 minutes. If it still fails, you have probably hit Groq's *daily* token cap; try again later or use another model via `GROQ_MODEL`.
- **"Can't reach the backend" in the UI** → make sure `uvicorn api:app --reload --port 8000` is still running in its own terminal.
- **CORS error in the browser console** → the frontend must run on `localhost:5173` (Vite's default); if you changed the port, update `ALLOWED_ORIGINS` in `api.py` to match.
- **"ADZUNA_APP_ID / ADZUNA_APP_KEY not configured"** → add both to `.env` and restart `uvicorn` so it picks up the new variables.
- **No job search results** → try removing the location filter or picking "Any level" for experience; Adzuna's India coverage is good but not exhaustive for every city/role combination.

## Roadmap / Ideas for Later

- [ ] Deploy backend (Render) + frontend (Vercel) with CORS wired between them
- [ ] Auth so users can save multiple resume versions

## Author

**Apeksha Agarwal** — 3rd-year B.Tech (AI & ML), BIT Mesra · [GitHub](https://github.com/ApekshaAgarwal25)
