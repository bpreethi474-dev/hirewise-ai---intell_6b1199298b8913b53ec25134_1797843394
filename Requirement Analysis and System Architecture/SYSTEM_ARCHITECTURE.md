# Milestone 1 — System & AI Agent Architecture (Task 1.2 / Subtask 1.2.1)

**Owner:** M4 (`chitrabodimalla2006`)  
**WBS Tasks:** `1.2`, `1.2.1`  
**Status:** Completed (logical architecture ready for team verification)

---

## 1. End-to-End Application Architecture

This diagram shows the approved technology layers: **React + TypeScript + Vite + Tailwind CSS frontend**, **FastAPI backend**, **PyPDF / python-docx document processing**, **LangChain + LangGraph agent workflow**, **Google Gemini API**, and the **logical persistence layer**.

```mermaid
flowchart TD
    R["Recruiter"] --> UI["React + TypeScript + Vite + Tailwind CSS UI"]
    UI -->|"REST / JSON + Multipart Upload"| API["FastAPI Backend (Pydantic Validation & Routing)"]

    subgraph DOC["Document Processing (M5)"]
        UP["File Validator (Type, Size, Safe Name)"]
        PARSE["PDF / DOCX Extractor (PyPDF & python-docx)"]
        PRE["Text Preprocessor & Section Cleaner"]
        PROFILE["Structured Candidate Profile Extractor"]
        UP --> PARSE --> PRE --> PROFILE
    end

    subgraph AI["AI Screening Engine (M2)"]
        JD["Job Description Parser"]
        MATCH["Deterministic Job-Criteria Matcher"]
        LG["LangGraph Agent Workflow Orchestrator"]
        LC["LangChain Prompt & Structured Output Layer"]
        VAL["Output Schema & Evidence Validator"]
        JD --> MATCH
        LG --> LC
        LC --> VAL
    end

    GEMINI["Google Gemini API (Server-Side Only)"]
    DB[("Database Layer (TBD / SQLite Candidate)")]
    STORE[("Private Upload Storage (./data/uploads)")]

    API --> UP
    API --> STORE
    API --> JD
    PROFILE --> MATCH
    MATCH --> LG
    LC -->|"HTTPS + GEMINI_API_KEY"| GEMINI
    GEMINI -->|"Structured Screening JSON"| LC
    VAL -->|"Score + Skills + Explanation + model_mode"| API
    VAL --> DB
    PROFILE --> DB
    JD --> DB
    DB --> API
    API -->|"Typed JSON + review_required: true"| UI
```

---

## 2. LangGraph Candidate Screening Agent Workflow

```mermaid
stateDiagram-v2
    [*] --> parse_job_description
    parse_job_description --> prepare_candidate_evidence
    prepare_candidate_evidence --> calculate_match_features
    calculate_match_features --> generate_explanation
    generate_explanation --> validate_result: Gemini / LangChain output
    validate_result --> finalize_result: Schema & evidence valid
    validate_result --> safe_fallback: Invalid JSON / timeout / rate limit
    safe_fallback --> finalize_result: Marked error or mock
    finalize_result --> [*]: Recruiter review required
```

### Node Responsibilities
| Node | Input | Output | Safeguard |
| :--- | :--- | :--- | :--- |
| `parse_job_description` | Raw job title & description | Structured required/preferred skills & experience criteria | Handles missing/ambiguous fields gracefully |
| `prepare_candidate_evidence` | Structured `CandidateProfile` | Sanitized, job-relevant evidence bundle | Excludes unnecessary personal contact fields; treats text as untrusted data |
| `calculate_match_features` | Structured JD + candidate evidence | `matching_skills`, `missing_skills`, match features | Transparent, repeatable job-related criteria only |
| `generate_explanation` | Match features + evidence | Constrained screening summary & relevance score | Gemini called server-side via LangChain; never leaks API key |
| `validate_result` | Raw AI output | Validated typed object | Verifies score bounds, required fields, and evidence references |
| `finalize_result` | Validated output or fallback | Final `ScreeningResult` | Always sets `review_required: true` and honest `model_mode` (`live` or `mock`) |

---

## 3. Component Boundaries & Integration Notes
- **Frontend (`React + TypeScript + Vite + Tailwind CSS`) — M3:** Communicates exclusively with FastAPI over `VITE_API_BASE_URL`. Contains zero API keys and zero AI SDK calls.
- **Backend (`FastAPI`) — M3:** Owns request validation, error shaping, orchestration between M5 and M2 modules, and OpenAPI schema generation.
- **Document Processing (`PyPDF`, `python-docx`) — M5:** Validates files safely, extracts selectable text, preprocesses text, and produces normalized candidate profiles without inventing missing fields.
- **AI Screening (`LangChain`, `LangGraph`, `Google Gemini`) — M2:** Orchestrates job parsing, matching, Gemini explanation generation, schema validation, and safe fallback.
- **Persistence — TBD:** Keep storage behind a repository/service layer so SQLite (local dev) or another approved database can be used without duplicating models.
