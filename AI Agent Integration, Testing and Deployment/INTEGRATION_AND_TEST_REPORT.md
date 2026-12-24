# Milestone 5 — Integration & Validation Test Report (M1)

**Owner:** M1 — Preethi B (Leader)  
**WBS Tasks:** `5.1`, `5.1.1`, `5.1.2`, `5.2`, `5.2.1`, `5.2.2`  
**Branch:** `feature/m1-integration-testing-deployment` (branched from `origin/main` at `802de55`)  
**Date Verified:** 2026-12-23

---

## 1. Unified Automated Test Execution

**Command run from repository root:**
```powershell
.\.venv\Scripts\python.exe -m pytest `
  "Resume Upload and Intelligent Information Extraction Module\tests\test_resume_processing.py" `
  "AI-Powered Candidate Analysis and Screening Engine\tests\test_ai_screening.py" `
  "Recruitment Management Web Application and Dashboard\tests\test_backend_api.py" `
  "AI Agent Integration, Testing and Deployment\tests\test_e2e_integration.py" -v
```

**Verified Result:**
- **Total:** `38 passed in 2.72s` (exit code `0`)
  - **M5 — Resume Upload & Extraction (`test_resume_processing.py`):** `14 passed`
  - **M2 — AI Screening Engine (`test_ai_screening.py`):** `11 passed`
  - **M3 — FastAPI Backend API (`test_backend_api.py`):** `7 passed`
  - **M1 — End-to-End Integration (`test_e2e_integration.py`):** `6 passed`

---

## 2. Subtask Validation Matrix

| Subtask | Area Validated | Test Evidence | Status |
| :--- | :--- | :--- | :--- |
| **5.1.1** | Complete workflow: PDF/DOCX upload → extraction → JD analysis → matching → screening → ranking → comparison → SQLite persistence | `test_e2e_upload_pdf_docx_analyze_screen_rank_compare_persist` | **Passed** |
| **5.1.2** | LangGraph agent execution, simulated live Gemini schema validation, outage fallback to honest `model_mode="mock"`, PII stripping & prompt-injection resistance | `test_e2e_simulated_live_gemini_strips_pii_and_resists_prompt_injection`, `test_e2e_gemini_outage_falls_back_honestly_to_mock`, `test_langgraph_agent_batch_ranking_comparison_and_contract` | **Passed** |
| **5.2.1** | Valid PDF/DOCX, blank PDF (no OCR), empty DOCX, zero-byte files, corrupt files, unsupported MIME/extension, oversized files, path traversal, batch partial failure (`207 Multi-Status`), duplicates | `test_resume_processing.py` (14 tests) + `test_e2e_batch_partial_failure_with_corrupt_and_valid_files` | **Passed** |
| **5.2.2** | Matching repeatability/determinism, score breakdown consistency, FastAPI `/health`, `/openapi.json`, CORS headers, error payloads, no secret leakage | `test_e2e_score_consistency_across_repeated_screening_runs`, `test_e2e_health_never_exposes_secrets_and_openapi_routes_exist`, `test_backend_api.py` (7 tests) | **Passed** |

---

## 3. Issues Identified & Notes
1. **HTTP `207 Multi-Status` on mixed-validity batch uploads:** Verified and documented — `/resumes/upload` returns `200` when all files succeed and `207` when a batch contains both valid and invalid files.
2. **Response envelope for `GET /candidates`:** Verified as `{"total": <int>, "candidates": [...]}`.
3. **Frontend production build (`npm install && npm run build`):** Attempted locally inside `Recruitment Management Web Application and Dashboard/frontend`, but `npm install` stalled for over 3 minutes with no `node_modules` created and was cancelled. Backend/API integration is verified via automated tests; run `npm install && npm run build` interactively in a terminal with npm registry access to complete frontend bundle verification before cloud deployment.
4. **Live Gemini smoke test:** Live Google Gemini call path is verified with a simulated LangChain LLM runnable (`FakeLiveGeminiLLM`) and outage fallback (`FakeBrokenGeminiLLM`). Real network calls against Google Gemini require setting `AI_MODE=live` in a local `.env` with a valid `GEMINI_API_KEY`.
5. **Cloud deployment:** Container & local runner configs are prepared under `deployment/`; live cloud hosting provider and deployed URL remain **Pending** team selection.
