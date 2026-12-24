# HireWise AI

HireWise AI is a recruitment screening tool built for hiring teams that deal with large stacks of PDF and DOCX resumes. Instead of skimming every document by hand, recruiters can upload resumes, paste or save a job description, and get transparent, evidence-backed match breakdowns and summaries to speed up initial shortlisting.

> **Important:** HireWise AI is decision-support only. Every screening result sets `review_required: true`, never auto-rejects candidates, and strips personal contact details before running matching or LLM calls. A human recruiter always makes the final call.

---

## What It Does

- **Resume Upload & Parsing** — Accepts single or bulk `.pdf` and `.docx` uploads with file type/MIME checks, size limits, path-traversal protection, duplicate detection, and `207 Multi-Status` reporting for mixed batches. Uses `pypdf` and `python-docx` (no OCR for scanned/image-only PDFs).
- **Candidate Profile Structuring** — Cleans extracted text and structures skills, education, experience, certifications, and projects. Missing details stay `null` or `unknown` instead of being guessed.
- **Job Description Analysis & Matching** — Parses job descriptions into required/preferred skills, education requirements, minimum years of experience, and responsibilities. Evaluates candidates using a repeatable 0–100 breakdown:
  - Required skills: **55%**
  - Preferred skills: **15%**
  - Relevant experience: **20%**
  - Education alignment: **10%**
- **AI Screening Agent (LangChain + LangGraph + Gemini)** — Runs a 6-node LangGraph workflow (`parse_job_description` → `prepare_candidate_evidence` → `calculate_match_features` → `generate_explanation` → `validate_result` → `finalize_result` / `safe_fallback`). Resume text is wrapped in `<candidate_evidence>` tags to resist prompt injection. If `GEMINI_API_KEY` is missing or the API call fails, it falls back cleanly to deterministic summaries and labels `model_mode: "mock"`.
- **FastAPI Backend & SQLite Storage** — Serves typed REST endpoints with OpenAPI docs at `/docs`, consistent error shapes, CORS configuration, and local SQLite persistence.
- **Recruiter Dashboard (React + TypeScript + Vite + Tailwind)** — Pages for Overview, Resume Uploads, Jobs, Candidates, and Screening Results (rankings, score bars, matching/missing skills, and side-by-side comparison).

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons |
| Backend | Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLite |
| Document Parsing | `pypdf`, `python-docx` |
| AI / Orchestration | Google Gemini (`langchain-google-genai`), LangChain, LangGraph |
| Testing | `pytest`, FastAPI `TestClient` / `httpx` |
| Containers | Docker, Docker Compose, Nginx |

---

## Repository Structure

```text
hirewise-ai/
├── Requirement Analysis and System Architecture/   # M4: Scope, FR/NFR, architecture, env setup
├── Resume Upload and Intelligent Information Extraction Module/
│   ├── resume_processing/                          # M5: Upload validation, parsing, profile extraction
│   └── tests/test_resume_processing.py
├── AI-Powered Candidate Analysis and Screening Engine/
│   ├── ai_screening/                               # M2: JD parser, matcher, Gemini client, LangGraph agent
│   └── tests/test_ai_screening.py
├── Recruitment Management Web Application and Dashboard/
│   ├── backend/                                    # M3: FastAPI REST API + SQLite repository
│   ├── frontend/                                   # M3: React + TS + Vite + Tailwind dashboard
│   └── tests/test_backend_api.py
├── AI Agent Integration, Testing and Deployment/
│   ├── deployment/                                 # M1: Dockerfiles, compose, nginx, local launch script
│   ├── tests/test_e2e_integration.py               # M1: End-to-end integration test suite
│   ├── INTEGRATION_AND_TEST_REPORT.md
│   └── FINAL_PROJECT_DOCUMENTATION.md
├── .env.example                                    # Safe environment template (never commit .env)
├── requirements.txt                                # Shared Python dependencies
├── verify_env.py                                   # Local Python & .env sanity check
└── TEAM_PROGRESS.md                                # Verified progress register
```

Root-level reference docs: `MASTER_PROJECT_GUIDE.md`, `TEAM_MEMBER_REGISTRY.md`, `TEAM_ALLOCATION.md`, `WORK_BREAKDOWN_STRUCTURE.md`, `DEVELOPMENT_WORKFLOW.md`, `API_CONTRACTS.md`, `DATABASE_SCHEMA.md`, and `AI_AGENT_ARCHITECTURE.md`.

---

## Getting Started Locally

### 1. Set up Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your values locally (never commit `.env`):

```powershell
Copy-Item .env.example .env
# In Command Prompt (cmd.exe), use:
# copy .env.example .env
```

- Keep `AI_MODE=mock` if you want to run without calling Google Gemini.
- Set `GEMINI_API_KEY=<your-key>` and `AI_MODE=live` to enable live Gemini explanations on the backend.
- Verify your setup:

```powershell
python verify_env.py
```

### 3. Start the Backend and Frontend

**Quick launch (Windows PowerShell):**

```powershell
powershell -ExecutionPolicy Bypass -File "AI Agent Integration, Testing and Deployment\deployment\start_local.ps1"
```

**Or run them separately:**

```powershell
# Backend (http://localhost:8000 | Swagger docs: http://localhost:8000/docs)
uvicorn backend.main:app --app-dir "Recruitment Management Web Application and Dashboard" --reload --port 8000

# Frontend (http://localhost:5173)
cd "Recruitment Management Web Application and Dashboard\frontend"
copy .env.example .env
npm install
npm run dev
```

**With Docker Compose:**

```powershell
docker compose -f "AI Agent Integration, Testing and Deployment/deployment/docker-compose.yml" up --build
```

---

## API Overview

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health, DB check, active AI mode (`live`/`mock`), upload limits |
| `POST` | `/resumes/upload` | Single or batch PDF/DOCX upload (`200` or `207 Multi-Status`) |
| `GET` | `/candidates` | List extracted candidate profiles |
| `GET` / `DELETE` | `/candidates/{candidate_id}` | View or delete a candidate profile |
| `POST` | `/jobs/analyze` | Parse a raw job description into structured criteria |
| `POST` / `GET` | `/jobs` | Create or list job descriptions |
| `GET` / `PUT` / `DELETE` | `/jobs/{job_id}` | Retrieve, update, or delete a job description |
| `POST` | `/jobs/{job_id}/screen` | Run the LangGraph screening agent and store ranked results |
| `GET` | `/jobs/{job_id}/results` | Retrieve saved screening results for a job |
| `POST` | `/jobs/{job_id}/compare` | Side-by-side ranked candidate comparison |

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

---

## Running Tests

Run the full suite across all modules from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest `
  "Resume Upload and Intelligent Information Extraction Module\tests\test_resume_processing.py" `
  "AI-Powered Candidate Analysis and Screening Engine\tests\test_ai_screening.py" `
  "Recruitment Management Web Application and Dashboard\tests\test_backend_api.py" `
  "AI Agent Integration, Testing and Deployment\tests\test_e2e_integration.py" -v
```

Latest verified run: **38 passed in 2.72s** (14 resume processing, 11 AI screening, 7 backend API, 6 end-to-end integration).

---

## Known Limitations

- **No OCR:** Scanned or image-only PDFs return a clear warning instead of running OCR.
- **No built-in user authentication:** Recruiter login/SSO is not part of the current MVP scope.
- **Cloud deployment pending:** Docker and Compose configs are ready under `AI Agent Integration, Testing and Deployment/deployment/`, while choosing a live hosting provider and public URL is still pending.
- **Mock vs. Live Gemini:** Automated tests exercise the live Gemini code path via simulated LangChain runnables; live API calls require a valid `GEMINI_API_KEY` with `AI_MODE=live`.

---

## Team

| Member | ID | Role & Milestone |
| :--- | :--- | :--- |
| Preethi B (Leader) | M1 | Integration, testing, deployment & final docs (Milestone 5) |
| D Ramyashree (`ramyabasappadt63`) | M2 | Job analysis, matching, Gemini/LangChain/LangGraph engine (Milestone 3) |
| Anushree K S (`anu.svns2007`) | M3 | FastAPI REST backend & React recruitment dashboard (Milestone 4) |
| Chitra (`chitrabodimalla2006`) | M4 | Requirements, system architecture & environment setup (Milestone 1) |
| `gajulapadmavathi19` | M5 | Resume upload, PDF/DOCX parsing & profile extraction (Milestone 2) |
