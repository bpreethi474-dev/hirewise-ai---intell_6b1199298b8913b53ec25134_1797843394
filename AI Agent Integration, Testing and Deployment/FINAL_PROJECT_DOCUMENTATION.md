# HireWise AI — Final Project Documentation & Demonstration Guide (M1)

**Project:** HireWise AI — Intelligent Candidate Screening and Recruitment Automation System  
**Team Leader:** M1 — Preethi B (`bpreethi474-dev`)  
**WBS Milestone:** Milestone 5 (`5.1–5.3`)  
**Repository:** `https://github.com/bpreethi474-dev/hirewise-ai---intell_6b1199298b8913b53ec25134_1797843394`

---

## 1. Team Contributions (Merged into `main`)
| Member | ID | Milestone | Delivered Module | PR / Branch |
| :--- | :--- | :--- | :--- | :--- |
| Preethi B (Leader) | M1 | Milestone 5 | E2E integration tests, deployment configs, final docs & demo guide | `feature/m1-integration-testing-deployment` |
| D Ramyashree (`ramyabasappadt63`) | M2 | Milestone 3 | JD processing, deterministic matcher, Gemini/LangChain client, LangGraph screening agent | PR #3 (`feature/m2-ai-screening`) |
| Anushree K S (`anu.svns2007`) | M3 | Milestone 4 | FastAPI REST backend, SQLite repository, React + TypeScript + Vite + Tailwind dashboard | PR #4 (`feature/m3-api-dashboard`) |
| Chitra (`chitrabodimalla2006`) | M4 | Milestone 1 | FR/NFR scope, system & AI agent architecture, `.env.example`, environment setup | PR #1 (`feature/m4-requirements-architecture`) |
| `gajulapadmavathi19` | M5 | Milestone 2 | PDF/DOCX upload validation, PyPDF/python-docx extraction, preprocessing, candidate profile structuring | PR #2 (`feature/m5-resume-processing`) |

---

## 2. Technology Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLite
- **Document Processing:** `pypdf`, `python-docx` (no unapproved OCR)
- **AI & Orchestration:** Google Gemini (`langchain-google-genai`), LangChain (`langchain-core`), LangGraph (`StateGraph`)
- **Testing & Packaging:** `pytest`, `httpx` / FastAPI `TestClient`, Docker + Docker Compose + Nginx

---

## 3. System & AI Agent Architecture
```mermaid
flowchart TD
    R["Recruiter"] --> UI["React + TypeScript + Vite + Tailwind UI"]
    UI --> API["FastAPI Backend (M3)"]
    API --> M5["Resume Processing (M5: PyPDF / python-docx)"]
    M5 --> DB[("SQLite Database")]
    API --> M2["AI Screening Engine (M2: LangGraph Agent)"]
    M2 --> LC["LangChain Structured Prompt Layer"]
    LC --> GEMINI["Google Gemini API (Server-Side Only)"]
    M2 --> DB
    DB --> API
    API -->|"Typed JSON + model_mode + review_required: true"| UI
```

**LangGraph Screening Nodes:**
1. `parse_job_description` — extracts required/preferred skills, education, experience level/years, and responsibilities.
2. `prepare_candidate_evidence` — strips `name`, `email`, and `phone` (privacy & fairness).
3. `calculate_match_features` — repeatable **55 / 15 / 20 / 10** score breakdown (required skills / preferred skills / experience / education).
4. `generate_explanation` — invokes Google Gemini via LangChain with `<candidate_evidence>` prompt-injection delimiters, or honestly falls back to deterministic mock mode.
5. `validate_result` — checks score bounds, summary presence, and valid `model_mode`.
6. `safe_fallback` / `finalize_result` — always sets `review_required: true` and returns structured `ScreeningResult`.

---

## 4. Security & Responsible AI Safeguards
- **Human-in-the-loop:** Every screening response carries `review_required: true`; AI never auto-rejects candidates.
- **No secret exposure:** `GEMINI_API_KEY` stays strictly server-side in `.env` (gitignored); `/health` never exposes secrets.
- **Fairness & privacy:** Personal contact fields (`name`, `email`, `phone`) are stripped before matching and LLM calls; protected attributes are never scored.
- **Honest mock/live labeling:** `model_mode` is always explicitly `"live"` or `"mock"`.
- **Prompt-injection defense:** Resume text is wrapped in `<candidate_evidence>` data delimiters and deterministic scoring cannot be overridden by injected instructions.

---

## 5. Verified Test Summary
Run all 38 tests from repo root:
```powershell
.\.venv\Scripts\python.exe -m pytest `
  "Resume Upload and Intelligent Information Extraction Module\tests\test_resume_processing.py" `
  "AI-Powered Candidate Analysis and Screening Engine\tests\test_ai_screening.py" `
  "Recruitment Management Web Application and Dashboard\tests\test_backend_api.py" `
  "AI Agent Integration, Testing and Deployment\tests\test_e2e_integration.py" -v
```
**Result:** `38 passed in 2.72s` (M5: 14, M2: 11, M3: 7, M1 E2E: 6).

See [INTEGRATION_AND_TEST_REPORT.md](INTEGRATION_AND_TEST_REPORT.md) for the full subtask verification matrix and known limitations.

---

## 6. Final Demonstration Sequence
1. **Show architecture & scope:** Open `Requirement Analysis and System Architecture/SYSTEM_ARCHITECTURE.md`.
2. **Start locally:** Run `AI Agent Integration, Testing and Deployment\deployment\start_local.ps1` (or Docker Compose via `deployment/docker-compose.yml`).
3. **Verify health & API docs:** Open `http://localhost:8000/health` (confirm `database_status: "ok"` and honest `ai_mode`) and `http://localhost:8000/docs`.
4. **Create / analyze a job description:** Use the Jobs page or `POST /jobs/analyze` + `POST /jobs`.
5. **Upload sample PDF & DOCX resumes:** Show valid extraction plus safe rejection of an invalid/corrupt file (`207 Multi-Status`).
6. **Run AI screening & explain results:** Show ranked candidate list, score breakdown (55/15/20/10), matching/missing skills, evidence-based summary, `model_mode` badge, and `review_required: true`.
7. **Compare candidates side by side:** Show the comparison view highlighting shared matching skills and gaps.
8. **State limitations honestly:** Explain no OCR for scanned PDFs, decision-support-only design, and cloud hosting/live URL pending team confirmation.
