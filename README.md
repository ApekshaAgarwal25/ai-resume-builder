# AI Resume Builder

An AI-powered resume builder that generates ATS-friendly resumes from a student
profile and job description, scores them, and suggests improvements — built
with CrewAI, FastAPI, and React.

## Status
- [x] Phase 1 - CrewAI resume generation
- [x] Phase 2 - React UI
- [x] Phase 3 - AI job search (this README covers all three)

## Phase 1 - CrewAI Resume Generation

### Agents
| Agent | Role |
|---|---|
| Resume Writer | Drafts an ATS-friendly resume in Markdown tailored to the job description |
| ATS Reviewer | Scores the resume 0-100, checks keyword match, lists strengths/weaknesses |
| Career Coach | Identifies skill gaps and writes a 30/60/90-day improvement roadmap |

The three agents run **sequentially**: Resume Writer → ATS Reviewer → Career
Coach, with each later agent given the earlier agents' output as context.

### Setup

1. **Clone and enter the project**
   ```bash
   git clone <your-repo-url>
   cd ai_resume_builder
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Add your Groq API key**
   - Get a free key at https://console.groq.com/keys
   - Copy `.env.example` to `.env`
   - Paste your key into `GROQ_API_KEY`

5. **Edit your inputs** (optional — sample files are already provided)
   - `inputs/student_profile.txt`
   - `inputs/job_description.txt`

6. **Run it**
   ```bash
   python main.py
   ```

7. **Check the outputs** in the `output/` folder:
   - `resume.md` — the generated resume
   - `ats_report.md` — ATS score, keyword match, strengths/weaknesses
   - `improvement_plan.md` — missing skills, certifications, roadmap

### Project Structure
```
ai_resume_builder/
├── main.py           # CLI entry point (Phase 1)
├── agents.py          # Resume Writer, ATS Reviewer, Career Coach agents
├── tasks.py           # Task definitions bound to each agent
├── crew.py            # Assembles agents + tasks into a sequential Crew
├── requirements.txt
├── .env.example
├── inputs/
│   ├── student_profile.txt
│   └── job_description.txt
└── output/
    ├── resume.md
    ├── ats_report.md
    └── improvement_plan.md
```

### Troubleshooting
- **`EnvironmentError: GROQ_API_KEY not found`** → make sure you copied
  `.env.example` to `.env` (not just edited the example file) and that `.env`
  sits in the same folder as `main.py`.
- **Rate limit errors from Groq** → the free tier has request-per-minute
  limits; wait a minute and re-run, or lower `temperature`/reduce task count.
- **CrewAI import errors** → double check you're inside the virtual
  environment (`which python` should point into `venv/`).

---
Both phases are complete. See below for Phase 3.

## Phase 3 - AI Job Search

### Why Adzuna instead of LinkedIn

LinkedIn does not offer a public API for **searching** job listings. Their
official API only lets a company post jobs on its own behalf — there's no
endpoint for "search jobs matching X." Scraping linkedin.com directly is
against their Terms of Service and isn't something this project does.

Instead, Phase 3 uses **Adzuna** (`developer.adzuna.com`), a legitimate job
search aggregator with a free public API. It indexes millions of real
listings — including many that are cross-posted from LinkedIn and other job
boards — across 12 countries, including India. This is a defensible,
ToS-respecting substitute that still fulfills the spirit of "search real job
listings relevant to the resume."

### Setup

1. Register a free account at https://developer.adzuna.com and create an app
   to get an **App ID** and **App Key**.
2. Add both to your `.env` file:
   ```
   ADZUNA_APP_ID=your_app_id
   ADZUNA_APP_KEY=your_app_key
   ADZUNA_COUNTRY=in
   ```
3. Restart `uvicorn` (`Ctrl+C`, then re-run it) so it picks up the new
   environment variables.

### How it works

1. After generating a resume, open the **Job Search** tab.
2. Optionally set a **Location** and **Experience** level, then click
   **Search Jobs**.
3. The backend (`job_search.py`):
   - Extracts a search query from the job description's title
   - Extracts your skill list from the generated resume
   - Queries Adzuna with those terms plus your filters
   - Scores each listing by what percentage of your skills appear in it
   - Returns listings **sorted by that match score** (highest first)
4. Each result shows company, title, location, salary (if listed), match
   score, and an **Apply** link that opens the original posting.

### Troubleshooting
- **"ADZUNA_APP_ID / ADZUNA_APP_KEY not configured"** → you skipped the
  Setup step above, or forgot to restart `uvicorn` after editing `.env`.
- **502 error from `/search-jobs`** → Adzuna rejected the request or is
  unreachable; check the `uvicorn` terminal for the underlying error.
- **No results** → try removing the location filter or picking "Any level"
  for experience; Adzuna's India coverage is good but not exhaustive for
  every city/role combination.

### Phase 3 file structure
```
ai_resume_builder/
├── job_search.py                          # Adzuna client, title/skill extraction, match scoring
└── resume-builder-ui/src/components/
    └── JobSearchTab.jsx                    # filters + results list, 4th tab in ResultsTabs
```

## Phase 2 - React UI

A FastAPI backend (`api.py`) wraps the same CrewAI pipeline from Phase 1
behind a `POST /generate-resume` endpoint. A Vite + React frontend
(`resume-builder-ui/`) uploads the two input files, shows a loading state
while the three agents run, then displays the resume, ATS report, and
improvement plan in tabs — with an ATS score gauge and per-tab `.md`
downloads.

### Running the backend

From the project root (same place you ran `python main.py`):

```bash
uvicorn api:app --reload --port 8000
```

Leave this running. You should see `Uvicorn running on http://127.0.0.1:8000`.
Visit `http://localhost:8000/docs` to confirm the API is up and see the
auto-generated Swagger UI.

### Running the frontend

In a **second** terminal:

```bash
cd resume-builder-ui
npm install
npm run dev
```

Then open the URL it prints — `http://localhost:5173`.

### Using it

1. Upload a `.txt` student profile and a `.txt` job description (the same
   sample files from `inputs/` work fine).
2. Click **Generate Resume**. This takes 30-90 seconds — it's making three
   real LLM calls to Groq, same as `main.py`.
3. Browse the Resume / ATS Report / Improvement Plan tabs, and use
   **Download .md** on any tab to save that file locally.

### Troubleshooting
- **"Can't reach the backend"** in the UI → make sure `uvicorn api:app
  --reload --port 8000` is still running in its own terminal.
- **CORS error in the browser console** → the frontend must run on
  `localhost:5173` (Vite's default port); if you changed the port, update
  `ALLOWED_ORIGINS` in `api.py` to match.
- **400 error on upload** → both files must be plain `.txt` and non-empty.
- **500 error on generate** → almost always a Groq API issue (bad/missing
  key, rate limit). Check the terminal running `uvicorn` for the full
  traceback.

### Phase 2 file structure
```
ai_resume_builder/
├── api.py                          # FastAPI backend (POST /generate-resume)
└── resume-builder-ui/
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css                # design tokens + global styles
        ├── pages/
        │   └── Dashboard.jsx        # ties upload + loading + results together
        ├── components/
        │   ├── UploadPanel.jsx      # dropzones, validation, submit
        │   ├── ResultsTabs.jsx      # tabbed markdown viewer + downloads
        │   ├── ScoreGauge.jsx       # ATS score dial (signature visual)
        │   └── LoadingSpinner.jsx
        └── services/
            └── api.js               # fetch wrapper for the backend
```