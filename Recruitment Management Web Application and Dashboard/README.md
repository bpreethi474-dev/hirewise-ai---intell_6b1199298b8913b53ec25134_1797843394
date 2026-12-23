# HireWise AI — Milestone 4: Backend API & Recruitment Dashboard (M3)

Owner: **M3 — Anushree K S (`anu.svns2007`)**  
Branch: `feature/m3-api-dashboard`

This module implements:
- **Task 4.1:** FastAPI REST API backend (`backend/`) integrated directly with M5's `resume_processing` module and M2's `ai_screening` LangChain/LangGraph/Gemini engine, plus SQLite persistence aligned with `DATABASE_SCHEMA.md`.
- **Task 4.2:** Responsive React + TypeScript + Vite + Tailwind CSS recruitment management interface (`frontend/`) with resume upload, job description CRUD/analysis, and candidate profile explorer.
- **Task 4.3:** Candidate screening results dashboard with rankings, matching/missing skills, transparent 55/15/20/10 score breakdowns, AI summaries, side-by-side comparison, loading indicators, error handling, and full FastAPI integration.

## Folder Structure

```text
Recruitment Management Web Application and Dashboard/
├── backend/
│   ├── config.py          # Env settings + M2/M5 module path registration
│   ├── database.py        # SQLite repository (jobs, candidates, resumes, candidate_profiles, screening_results)
│   ├── schemas.py         # Typed Pydantic schemas aligned with API_CONTRACTS.md
│   ├── main.py            # FastAPI app, CORS, error handlers, /health, OpenAPI docs
│   └── routes/
│       ├── resumes.py     # POST /resumes/upload (delegates to M5)
│       ├── candidates.py  # GET /candidates, GET/DELETE /candidates/{candidate_id}
│       └── jobs.py        # Jobs CRUD, /jobs/analyze, /jobs/{id}/screen, /jobs/{id}/results, /jobs/{id}/compare (delegates to M2)
├── tests/
│   └── test_backend_api.py
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── tailwind.config.js
    └── src/
        ├── api/client.ts
        ├── types/api.ts
        ├── components/    # Layout, StatusBadge, ScoreBar, AlertBanner, EmptyState
        └── pages/         # OverviewPage, ResumesPage, JobsPage, CandidatesPage, ScreeningPage
```

## REST API Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | API, SQLite DB, AI mode (`mock`/`live`), and upload limits (never exposes secrets) |
| `POST` | `/resumes/upload` | Single/batch PDF & DOCX upload via M5 `process_resume_bytes` + SQLite persistence |
| `GET` | `/candidates` | List all extracted candidate profiles |
| `GET` | `/candidates/{candidate_id}` | Get one candidate profile |
| `DELETE` | `/candidates/{candidate_id}` | Delete a candidate and associated screening records |
| `POST` | `/jobs/analyze` | Parse a job description into structured criteria (M2) |
| `POST` | `/jobs` | Create & persist a job description |
| `GET` | `/jobs` | List all job descriptions with screened counts |
| `GET` | `/jobs/{job_id}` | Get one job description |
| `PUT` | `/jobs/{job_id}` | Update a job description |
| `DELETE` | `/jobs/{job_id}` | Delete a job description and its screening results |
| `POST` | `/jobs/{job_id}/screen` | Screen stored or inline candidates via M2's LangGraph agent & persist results |
| `GET` | `/jobs/{job_id}/results` | Retrieve ranked screening results for a job |
| `POST` | `/jobs/{job_id}/compare` | Side-by-side ranked candidate comparison (M2) |

Interactive API documentation is served at `/docs` (Swagger UI) and `/redoc`.

## Running Locally

### 1. Start the FastAPI Backend

From the repository root (with `.venv` activated and `requirements.txt` installed):

```powershell
uvicorn backend.main:app --app-dir "Recruitment Management Web Application and Dashboard" --reload --port 8000
```

### 2. Start the React Dashboard

```powershell
cd "Recruitment Management Web Application and Dashboard\frontend"
copy .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`. Set `VITE_API_BASE_URL` in `frontend/.env` if the backend runs on a different host/port.

### 3. Run Backend Integration Tests

```powershell
pytest "Recruitment Management Web Application and Dashboard\tests\test_backend_api.py" -v
```

## Responsible AI & Security Notes

- `GEMINI_API_KEY` stays strictly server-side; the frontend only reads `VITE_API_BASE_URL`.
- Every screening result preserves `review_required: true` and honestly labels `model_mode` as `"live"` or `"mock"`.
- No raw server filesystem paths are exposed in API responses.
