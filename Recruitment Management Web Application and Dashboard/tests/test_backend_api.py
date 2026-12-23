"""Comprehensive tests for HireWise AI Milestone 4 FastAPI backend (M3).

Verifies:
- Health check, OpenAPI docs, and CORS headers
- Resume upload integrated with M5's `resume_processing` module (PDF/DOCX, invalid file)
- Candidate listing, detail retrieval, 404 error shape, and deletion
- Job CRUD, `POST /jobs/analyze` (M2), and validation error shape
- AI screening (`POST /jobs/{job_id}/screen`) integrated with M2's LangGraph agent
- Persistence and retrieval (`GET /jobs/{job_id}/results`) ordered by descending score
- Side-by-side comparison (`POST /jobs/{job_id}/compare`)
- Inline candidate payload compatibility matching M2's router contract
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

MILESTONE_DIR = Path(__file__).resolve().parents[1]
if str(MILESTONE_DIR) not in sys.path:
    sys.path.insert(0, str(MILESTONE_DIR))

from backend.config import BackendConfig  # noqa: E402
from backend.database import HireWiseDatabase  # noqa: E402
from backend.main import create_app  # noqa: E402


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    # Keep tests deterministic and isolated in mock mode
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("PERSIST_UPLOADS", "false")
    db_path = tmp_path / "test_hirewise.db"
    cfg = BackendConfig(
        cors_origins=["http://localhost:5173"],
        database_url=f"sqlite:///{db_path}",
        database_path=db_path,
    )
    app = create_app(config=cfg, db=HireWiseDatabase(db_path))
    return TestClient(app)


def test_health_and_openapi_docs(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database_status"] == "ok"
    assert data["ai_mode"] in {"mock", "live"}
    assert "gemini_api_key" not in data

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    for required_path in (
        "/resumes/upload",
        "/candidates",
        "/candidates/{candidate_id}",
        "/jobs",
        "/jobs/{job_id}",
        "/jobs/analyze",
        "/jobs/{job_id}/screen",
        "/jobs/{job_id}/results",
        "/jobs/{job_id}/compare",
    ):
        assert required_path in paths


def test_cors_header_for_frontend_origin(client: TestClient) -> None:
    res = client.options(
        "/jobs",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_resume_upload_and_candidate_lifecycle(client: TestClient) -> None:
    docx_bytes = _make_docx_bytes(
        [
            "Priya Sharma",
            "priya.sharma@example.com | +91-9876543210",
            "Skills",
            "Python, FastAPI, React, TypeScript, SQL, Docker",
            "Experience",
            "Software Engineer at Acme Tech (2022 - 2025)",
            "Built REST APIs using FastAPI and PostgreSQL.",
            "Education",
            "B.Tech in Computer Science, VTU, 2022",
        ]
    )

    upload = client.post(
        "/resumes/upload",
        files=[
            (
                "files",
                (
                    "priya_resume.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            )
        ],
    )
    assert upload.status_code == 200
    body = upload.json()
    assert body["total_files"] == 1
    assert body["succeeded"] + body["partial"] == 1
    profile = body["results"][0]["profile"]
    assert profile is not None
    candidate_id = profile["candidate_id"]

    listing = client.get("/candidates")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    detail = client.get(f"/candidates/{candidate_id}")
    assert detail.status_code == 200
    assert detail.json()["candidate_id"] == candidate_id

    missing = client.get("/candidates/does-not-exist")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"

    deleted = client.delete(f"/candidates/{candidate_id}")
    assert deleted.status_code == 200
    assert client.get("/candidates").json()["total"] == 0


def test_invalid_resume_upload_returns_stable_error(client: TestClient) -> None:
    upload = client.post(
        "/resumes/upload",
        files=[("files", ("notes.txt", b"not a resume", "text/plain"))],
    )
    assert upload.status_code == 422
    data = upload.json()
    assert data["failed"] == 1
    assert data["results"][0]["status"] == "error"
    assert data["results"][0]["error"]["code"]


def test_full_end_to_end_job_screen_results_compare_flow(client: TestClient) -> None:
    # 1. Upload two resumes (one strong match, one partial match)
    strong_docx = _make_docx_bytes(
        [
            "Ananya Rao",
            "ananya@example.com",
            "Skills",
            "Python, FastAPI, Docker, SQL, React, TypeScript, AWS",
            "Experience",
            "Senior Backend Engineer at CloudWorks (2020 - 2025)",
            "Led FastAPI microservices deployment on AWS with Docker.",
            "Education",
            "B.E. in Computer Science, 2020",
        ]
    )
    partial_docx = _make_docx_bytes(
        [
            "Rohan Verma",
            "rohan@example.com",
            "Skills",
            "Java, Spring Boot, SQL",
            "Experience",
            "Junior Developer at WebApps (2024 - 2025)",
            "Worked on REST endpoints.",
            "Education",
            "B.Sc Computer Science, 2024",
        ]
    )
    up = client.post(
        "/resumes/upload",
        files=[
            (
                "files",
                (
                    "ananya.docx",
                    strong_docx,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            ),
            (
                "files",
                (
                    "rohan.docx",
                    partial_docx,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            ),
        ],
    )
    assert up.status_code == 200
    assert up.json()["total_files"] == 2

    # 2. Analyze JD
    analyze = client.post(
        "/jobs/analyze",
        json={
            "title": "Senior Python Engineer",
            "description": (
                "Required skills: Python, FastAPI, Docker, SQL. "
                "Preferred skills: React, AWS. "
                "Minimum 3 years of experience. Bachelor's degree in Computer Science."
            ),
        },
    )
    assert analyze.status_code == 200
    assert "Python" in analyze.json()["required_skills"]

    # 3. Create Job
    created = client.post(
        "/jobs",
        json={
            "title": "Senior Python Engineer",
            "description": (
                "Required skills: Python, FastAPI, Docker, SQL. "
                "Preferred skills: React, AWS. "
                "Minimum 3 years of experience."
            ),
            "required_skills": ["Python", "FastAPI", "Docker", "SQL"],
            "preferred_skills": ["React", "AWS"],
            "min_years_experience": 3,
        },
    )
    assert created.status_code == 201
    job_id = created.json()["job_id"]

    # 4. Screen all stored candidates
    screen = client.post(f"/jobs/{job_id}/screen", json={})
    assert screen.status_code == 200
    summary = screen.json()
    assert summary["job_id"] == job_id
    assert summary["total_candidates"] == 2
    assert summary["review_required"] is True
    assert summary["model_mode"] == "mock"
    scores = [r["relevance_score"] for r in summary["results"]]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] > scores[1]

    # 5. Retrieve persisted results
    results = client.get(f"/jobs/{job_id}/results")
    assert results.status_code == 200
    res_body = results.json()
    assert res_body["total_candidates"] == 2
    assert res_body["results"][0]["relevance_score"] == scores[0]

    # 6. Side-by-side comparison
    compare = client.post(f"/jobs/{job_id}/compare", json={})
    assert compare.status_code == 200
    cmp_body = compare.json()
    assert len(cmp_body["items"]) == 2
    assert cmp_body["items"][0]["rank"] == 1
    assert cmp_body["items"][1]["rank"] == 2

    # 7. Update & delete job
    upd = client.put(f"/jobs/{job_id}", json={"title": "Lead Python Engineer"})
    assert upd.status_code == 200
    assert upd.json()["title"] == "Lead Python Engineer"

    deleted = client.delete(f"/jobs/{job_id}")
    assert deleted.status_code == 200
    assert client.get(f"/jobs/{job_id}").status_code == 404


def test_job_validation_error_shape(client: TestClient) -> None:
    res = client.post("/jobs", json={"title": "", "description": ""})
    assert res.status_code == 422
    body = res.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(body["error"]["details"], list)


def test_inline_screen_without_stored_job(client: TestClient) -> None:
    res = client.post(
        "/jobs/inline-job/screen",
        json={
            "job": {
                "title": "ML Engineer",
                "description": "Python and SQL required",
                "required_skills": ["Python", "SQL"],
            },
            "candidates": [
                {
                    "candidate_id": "cand-inline-1",
                    "skills": ["Python", "SQL"],
                    "experience": [],
                    "education": [],
                }
            ],
        },
    )
    assert res.status_code == 200
    assert res.json()["results"][0]["candidate_id"] == "cand-inline-1"
