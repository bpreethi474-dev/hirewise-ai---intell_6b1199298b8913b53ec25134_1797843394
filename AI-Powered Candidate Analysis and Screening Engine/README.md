# Milestone 3 — AI-Powered Candidate Analysis and Screening Engine

**Owner:** M2 — D Ramyashree (`ramyabasappadt63`)  
**WBS Tasks:** `3.1`, `3.1.1`, `3.1.2`, `3.2`, `3.2.1`, `3.2.2`  
**Branch:** `feature/m2-ai-screening`

## Module Structure
- `ai_screening/config.py` — Environment-backed configuration (`GEMINI_API_KEY`, `GEMINI_MODEL`, `AI_MODE`). Never logs or exposes keys.
- `ai_screening/schemas.py` — Typed Pydantic schemas compatible with M5's `CandidateProfile` and `API_CONTRACTS.md` baseline `ScreeningResult`.
- `ai_screening/job_processor.py` (**Task 3.1.1**) — Parses raw or structured job descriptions into required/preferred skills, education requirements, experience level/years, responsibilities, and selection criteria.
- `ai_screening/matcher.py` (**Task 3.1.2**) — Deterministic, repeatable matching and transparent 0–100 score weighting:
  - Required skills: **55 pts**
  - Preferred skills: **15 pts**
  - Experience relevance & years: **20 pts**
  - Education alignment: **10 pts**
- `ai_screening/gemini_client.py` (**Task 3.2.1**) — Google Gemini integration via LangChain with structured prompts, prompt-injection delimiters, PII stripping (`name`/`email`/`phone` never sent), and safe fallback labelled `model_mode="mock"`.
- `ai_screening/screening_agent.py` (**Task 3.2.2**) — Stateful LangGraph `StateGraph` coordinating `parse_job_description → prepare_candidate_evidence → calculate_match_features → generate_explanation → validate_result → (safe_fallback) → finalize_result`.
- `ai_screening/router.py` — FastAPI `APIRouter` ready for M3 (`4.1.2`) to mount (`POST /jobs/analyze`, `POST /jobs/{job_id}/screen`, `POST /jobs/{job_id}/compare`).

## Quick Usage
```python
from ai_screening import CandidateScreeningAgent

agent = CandidateScreeningAgent()  # Reads AI_MODE & GEMINI_API_KEY from .env
result = agent.screen(job_dict, candidate_profile_dict)
print(result.relevance_score, result.matching_skills, result.model_mode, result.review_required)
```

## Testing
```powershell
.\.venv\Scripts\python.exe -m pytest "AI-Powered Candidate Analysis and Screening Engine\tests\test_ai_screening.py" -v
```

## Notes for M3 & M1 Integration
- Every `ScreeningResult` preserves all 9 baseline `API_CONTRACTS.md` fields via `to_contract_dict()` and adds explainable fields (`score_breakdown`, `experience_match`, `education_match`, `recommendation`, `strengths`, `gaps`, `warnings`).
- Live Gemini mode runs only when `AI_MODE=live` and a non-placeholder `GEMINI_API_KEY` is configured on the backend; otherwise `model_mode` is honestly set to `"mock"`.
