# MASTER PROJECT GUIDE — HireWise AI

**Project Name:** HireWise AI — Intelligent Candidate Screening and Recruitment Automation System  
**Team Size:** 5 (M1–M5)  
**Repository:** `https://github.com/bpreethi474-dev/hirewise-ai---intell_6b1199298b8913b53ec25134_1797843394`  
**Default Branch:** `main`

## Confirmed Technology Stack
| Layer | Approved Choice | Notes |
| :--- | :--- | :--- |
| Frontend | React, TypeScript, Vite, Tailwind CSS | Preserve existing structure once created |
| Backend | Python, FastAPI | REST API with typed Pydantic schemas |
| Document Parsing | PyPDF, python-docx | PDF/DOCX only; OCR is not confirmed in scope |
| AI Orchestration | Google Gemini, LangChain, LangGraph | Server-side only; never expose API keys in frontend |
| Database | TBD (SQLite candidate for local dev) | Inspect repo and agree before committing a DB schema |
| Hosting | TBD | Confirm hosting provider prior to deployment |

## Core Governance Rules
1. Human oversight is mandatory — AI output is decision support only; never auto-reject candidates.
2. Do not score protected/sensitive characteristics (age, gender, religion, ethnicity, disability, photo, name, address).
3. Trace AI outputs to resume/job-description evidence; return `null`/`unknown` where evidence is missing.
4. Keep API keys server-side in `.env`; never commit secrets, real resumes, or `.env` to Git.
5. Clearly distinguish mock mode vs. live Gemini mode in API responses, logs, and UI.
6. Verify code and tests before marking any WBS task `Done`.
