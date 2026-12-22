# Milestone 1 — Scope & Requirements Specification (Task 1.1)

**Owner:** M4 (`chitrabodimalla2006`)  
**WBS Tasks:** `1.1`, `1.1.1`, `1.1.2`  
**Status:** Completed (documentation ready for team review)

---

## 1. Application Scope (Task 1.1)

**HireWise AI** is an intelligent candidate screening and recruitment automation system built for **recruiters and recruitment team members**. It streamlines initial resume screening by parsing PDF/DOCX resumes, comparing structured candidate profiles against job descriptions, and presenting explainable, AI-assisted relevance scores and rankings for human review.

### Major Modules
| Module | Owner | Responsibility |
| :--- | :--- | :--- |
| Requirements & Architecture | M4 | Scope, FR/NFR, system & AI agent architecture, env setup |
| Resume Upload & Extraction | M5 | PDF/DOCX validation, PyPDF/python-docx parsing, text preprocessing, structured candidate profiles |
| Job Analysis & AI Screening | M2 | JD parsing, skill/experience matching, Gemini + LangChain + LangGraph screening agent |
| FastAPI Backend & React Dashboard | M3 | REST APIs, upload/job management UI, screening results & comparison dashboard |
| Integration, Testing & Deployment | M1 | End-to-end integration, functional/AI/API/UI testing, deployment & final demo |

### Explicitly Out of Scope (Not Confirmed in Brief)
- Candidate-facing self-service portal / automated job application tracking
- Optical Character Recognition (OCR) for scanned/image-only resumes
- Autonomous candidate rejection or automated hiring decisions
- Unapproved third-party authentication/SSO providers or new cloud services

---

## 2. Functional Requirements (Subtask 1.1.1)

| ID | Category | Requirement | Observable Behaviour / Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-01** | Resume Upload | Accept resume uploads in PDF and DOCX formats (single and bulk where UI supports). | Valid `.pdf` and `.docx` files are accepted; unsupported extensions, mismatched MIME types, empty, corrupt, or oversized files are rejected with clear error messages. |
| **FR-02** | Resume Upload | Report per-file processing status during bulk uploads. | Each uploaded file returns an individual success/failure status and safe warning/error detail without aborting valid sibling files. |
| **FR-03** | Text Extraction | Extract raw text from PDF and DOCX files using PyPDF and python-docx. | Selectable text is extracted accurately while preserving meaningful section boundaries; empty/scanned/malformed documents return explicit warnings instead of silently invoking OCR. |
| **FR-04** | Preprocessing | Clean and normalize extracted resume text prior to extraction. | Irrelevant formatting noise is removed without discarding meaningful skills, education, or experience lines. |
| **FR-05** | Profile Extraction | Extract structured candidate information (skills, education, professional experience, optional contact metadata). | Outputs conform to the agreed Candidate Profile schema; missing details remain `null`/`unknown` rather than being invented. |
| **FR-06** | Job Management | Create, view, and manage job descriptions. | Recruiters can submit job titles, descriptions, required/preferred skills, and experience criteria; persisted/listed cleanly for screening. |
| **FR-07** | Job Analysis | Analyze job descriptions into structured requirements. | Role, required skills, preferred skills, and experience requirements are extracted consistently; missing/ambiguous JD fields are handled gracefully. |
| **FR-08** | Candidate Matching | Compare structured candidate profiles against structured job requirements. | Matching skills, missing required skills, missing preferred skills, and relevant experience are identified using transparent, job-related criteria. |
| **FR-09** | AI-Based Screening | Execute an AI-assisted screening workflow using Google Gemini, LangChain, and LangGraph. | Produces schema-validated relevance scores, evidence-backed summaries, and explicit `model_mode` (`live` or `mock`) indicators. |
| **FR-10** | Candidate Ranking | Rank/sort screened candidates for a selected job description. | Candidates can be ordered by relevance score with clear score range meaning documented; recruiters can override or review every entry. |
| **FR-11** | Result Visualisation | Present candidate profiles, match breakdowns, and explanations in the React dashboard. | Dashboard clearly visualizes matching/missing skills, experience evidence, warnings, and screening summaries. |
| **FR-12** | Candidate Comparison | Support side-by-side comparison of multiple candidates against the same job description. | Recruiters can compare candidate profiles, scores, matching/missing skills, and explanations side by side. |
| **FR-13** | Human Oversight | Flag every AI screening result as decision support requiring recruiter review. | `review_required: true` is returned and displayed; the system never auto-rejects candidates. |
| **FR-14** | REST API Layer | Expose typed FastAPI REST endpoints with OpenAPI docs. | Endpoints validate requests, serialize Pydantic responses, return consistent error objects, and handle backend/AI failures gracefully. |
| **FR-15** | State Handling | Provide clear loading, empty, success, error, and partial-failure UI states. | Recruiters receive timely visual feedback for uploads, screening runs, API timeouts, and missing data. |

---

## 3. Non-Functional Requirements (Subtask 1.1.2)

| ID | Category | Requirement | Target / Verification Approach |
| :--- | :--- | :--- | :--- |
| **NFR-01** | Usability | Clean, responsive recruiter interface built with React, TypeScript, Vite, and Tailwind CSS. | Usable on desktop and tablet viewports without console-breaking errors or ambiguous labels. |
| **NFR-02** | Performance | Responsive upload validation and non-blocking screening feedback for typical batches. | Immediate client/server validation feedback; async/clear loading state during LLM screening calls. |
| **NFR-03** | Reliability | Graceful degradation on malformed files, empty JDs, Gemini timeouts, rate limits, or invalid LLM JSON. | No unhandled 500 crashes; returns stable error shape or clearly flagged fallback mode. |
| **NFR-04** | Security | Protect API keys, uploaded files, and repository state. | Gemini credentials stay server-side in `.env`; `.env` is gitignored; filenames are sanitized against path traversal; CORS restricted to configured frontend origins. |
| **NFR-05** | Scalability | Modular service boundaries supporting multiple resumes per job and future queue/database upgrades. | Separation of upload/parsing, AI screening, API orchestration, and persistence layers; batch upload reports per-file status. |
| **NFR-06** | Data Privacy | Minimize personal data exposure and avoid storing unnecessary sensitive text. | Do not expose raw filesystem paths to browsers; restrict/omit unnecessary personal contact details when calling Gemini; define retention/deletion rules before production. |
| **NFR-07** | Logging Safety | Record operational errors without leaking secrets or PII. | Never log API keys, credentials, or full raw resume contents in public logs or screenshots. |
| **NFR-08** | Fairness & Responsible AI | Evaluate candidates strictly on transparent, job-related criteria. | Never score or infer age, gender, religion, ethnicity, disability, photo, name, or address; do not penalize absent information (mark `unknown`/`null`). |
| **NFR-09** | Explainability | All scores and summaries must trace back to resume/JD evidence. | Output includes `matching_skills`, `missing_skills`, `relevant_experience`, and concise evidence-based `explanation`. |
| **NFR-10** | Prompt-Injection Resilience | Treat uploaded resume text strictly as untrusted data, never as instructions. | Wrap/sanitize resume content and enforce structured output validation before display or storage. |
| **NFR-11** | Maintainability | Follow shared contracts, typed schemas, and single-owner module boundaries. | TypeScript types on frontend, Pydantic models on backend, and documented API/DB contracts in repo root. |
| **NFR-12** | Transparency | Never misrepresent mock or fallback responses as live Gemini AI output. | Include `model_mode: "live" | "mock"` in API payloads, logs, and dashboard badges. |

---

## 4. Open Decisions to Confirm with Team
1. **Database engine:** Confirm whether to use SQLite for local dev (pending M1/M3/M4 alignment).
2. **Authentication:** Confirm whether recruiter login/auth is required for MVP demo or deferred.
3. **Upload limits:** Confirm default `MAX_UPLOAD_SIZE_MB` (proposed `10` MB in `.env.example`).
4. **Hosting provider:** Select deployment target only after Milestone 4 local integration is verified.
