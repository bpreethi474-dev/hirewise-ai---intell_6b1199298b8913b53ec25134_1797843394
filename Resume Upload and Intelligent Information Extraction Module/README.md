# Milestone 2 — Resume Upload and Intelligent Information Extraction Module

**Owner:** M5 (`gajulapadmavathi19`)  
**Branch:** `feature/m5-resume-processing`  
**WBS Tasks:** `2.1`, `2.1.1`, `2.1.2`, `2.2`, `2.2.1`, `2.2.2`

---

## 1. Module Overview

This module provides a reusable, contract-aligned Python package (`resume_processing`) covering Milestone 2 of HireWise AI without modifying other team members' modules or duplicating the main FastAPI application or React frontend.

```text
Resume Upload and Intelligent Information Extraction Module/
├── info.txt                       # Original starter file (preserved)
├── README.md                      # Module documentation & integration guide
├── resume_processing/
│   ├── __init__.py                # Public package exports
│   ├── config.py                  # Env-driven limits & storage settings
│   ├── schemas.py                 # Typed Pydantic v2 models
│   ├── upload_handler.py          # 2.1.1: validation, MIME/signature checks, safe storage
│   ├── document_extractor.py      # 2.1.2: pypdf & python-docx text extraction (no OCR)
│   ├── text_preprocessor.py       # 2.2.1: cleaning, normalization, section splitting
│   ├── profile_extractor.py       # 2.2.2: evidence-based structured JSON extraction
│   ├── pipeline.py                # End-to-end single & batch processing facade
│   └── router.py                  # Reusable FastAPI APIRouter for POST /resumes/upload
└── tests/
    └── test_resume_processing.py  # Automated unit & API tests
```

---

## 2. Task Coverage

| Task | Description | Implementation |
| :--- | :--- | :--- |
| **2.1.1** | Safe PDF/DOCX upload handling | `upload_handler.py` + `router.py` (`POST /resumes/upload`): extension, MIME type, magic bytes (`%PDF-` / OOXML ZIP with `word/document.xml`), empty & oversized checks, ZIP-bomb limit, filename sanitization (path-traversal safe), opaque UUID storage filenames, duplicate hash warning, per-file batch status. |
| **2.1.2** | PDF & DOCX text extraction | `document_extractor.py`: `pypdf.PdfReader` (page-by-page extraction, encrypted/corrupt handling, explicit OCR-disabled error on blank/scanned PDFs) and `python-docx` `Document` (header contact extraction, body paragraphs & tables in visual order, merged cell deduplication). |
| **2.2.1** | Resume text preprocessing | `text_preprocessor.py`: NFKC Unicode normalization, ligature & smart punctuation fixes, PUA bullet normalization (`- `), zero-width/control char stripping, page-marker & divider removal, section boundary preservation (`split_into_sections`), and `<resume_data>` prompt-injection delimiter helper (`wrap_untrusted_resume_text`). |
| **2.2.2** | Structured candidate profile extraction | `profile_extractor.py`: deterministic, evidence-based extraction into typed Pydantic JSON (`name`, `email`, `phone`, `skills`, `education`, `certifications`, `experience`, `projects`, `warnings`, `extraction_status`). Missing details remain `null` or `[]` — never fabricated. |

---

## 3. Environment Variables

Uses the exact variable names already defined in `.env.example`:
- `MAX_UPLOAD_SIZE_MB` (default: `10`)
- `ALLOWED_UPLOAD_EXTENSIONS` (default: `.pdf,.docx`)
- `UPLOAD_STORAGE_DIR` (default: `./data/uploads`)
- `MAX_UPLOAD_FILES` (optional, default: `20` files per batch request)

---

## 4. Integration Guide (for M3 Backend & M2 AI Screening)

### Mounting the FastAPI Router (M3 — Task 4.1.1)
Add `Resume Upload and Intelligent Information Extraction Module` to `sys.path` (or package import path), then mount:

```python
from fastapi import FastAPI
from resume_processing.router import create_resume_router

app = FastAPI()
app.include_router(create_resume_router())
```

This exposes `POST /resumes/upload` accepting multipart `files` (single or multiple PDF/DOCX uploads) and returning:
- `200 OK` when all files succeed (`success` / `partial` without errors)
- `207 Multi-Status` for mixed batches (valid siblings are processed even when invalid files fail)
- `422 Unprocessable Entity` when all uploaded files fail validation/extraction
- `400 Bad Request` when no files or too many files are sent (`API_CONTRACTS.md` error shape)

### Calling the Python Pipeline Directly (M2 / M3 / M1)
```python
from resume_processing import process_resume_bytes, process_resume_upload_batch

result = process_resume_bytes(
    filename="resume.pdf",
    content=pdf_bytes,
    content_type="application/pdf",
)
if result.profile:
    full_json = result.profile.model_dump()
    baseline_contract_json = result.profile.to_contract_dict()
```

---

## 5. Candidate Profile Schema & Coordination Note

`CandidateProfile` preserves **all 10 baseline fields** from `API_CONTRACTS.md` verbatim (`candidate_id`, `name`, `email`, `phone`, `skills`, `education`, `experience`, `source_file_name`, `extraction_status`, `warnings`), and provides `to_contract_dict()` for strict 10-field compatibility.

**Proposed extensions for M2 & M3 coordination** (requested in Milestone 2 Task `2.2.2`, not yet written into root `API_CONTRACTS.md` or `DATABASE_SCHEMA.md`):
- `certifications: list[str]`
- `projects: list[ProjectEntry]` (`name`, `description`, `technologies`, `raw_text`)
- `extraction_mode: "deterministic"` (explicitly distinguishing rule-based extraction from any future LLM extraction)

---

## 6. Privacy, Fairness & Scope Safeguards
- **No OCR:** Scanned/image-only PDFs return an explicit `NO_EXTRACTABLE_TEXT` error explaining OCR is not enabled.
- **No fabrication:** Absent fields remain `null` or `[]` with explicit entries in `warnings`.
- **No protected attributes:** Gender, DOB, age, religion, ethnicity, marital status, nationality, photo, and street address are not extracted into `CandidateProfile`.
- **No path/PII leakage:** API responses return opaque `<uuid>.<ext>` `storage_reference` values (never absolute host paths) and do not return full raw resume text. Logs record metadata only.
- **Frontend UI boundary:** React upload UI (`4.2.2`) remains owned by **M3**. This module supplies the backend upload handler, parser, extractor, and reusable FastAPI router.

---

## 7. Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest "Resume Upload and Intelligent Information Extraction Module\tests\test_resume_processing.py" -v
```

Latest verified run: `14 passed in 2.96s` (Python `3.13.7`, `pytest 9.2.0`, `fastapi 0.168.4`, `pypdf 7.2.0`, `python-docx 1.2.0`, `pydantic 2.14.4`).
