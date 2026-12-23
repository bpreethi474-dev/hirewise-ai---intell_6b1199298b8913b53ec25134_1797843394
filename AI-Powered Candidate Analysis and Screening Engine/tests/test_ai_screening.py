"""Unit and workflow tests for Milestone 3 AI screening engine (M2).

Run from repo root:
  .\\.venv\\Scripts\\python.exe -m pytest "AI-Powered Candidate Analysis and Screening Engine\\tests\\test_ai_screening.py" -v
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

MODULE_ROOT = Path(__file__).resolve().parents[1]
if str(MODULE_ROOT) not in sys.path:
    sys.path.insert(0, str(MODULE_ROOT))

from ai_screening import (  # noqa: E402
    CandidateScreeningAgent,
    GeminiScreeningClient,
    JobDescriptionInput,
    ScreeningConfig,
    match_candidate_to_job,
    process_job_description,
    router,
)
from ai_screening.matcher import prepare_candidate_evidence  # noqa: E402


SAMPLE_JD = """
Job Title: Backend AI Engineer
Required Skills:
- Python, FastAPI, PostgreSQL
- LangChain and LangGraph
- 3+ years of experience in backend systems
Education:
- Bachelor's degree in Computer Science
Preferred Skills:
- Docker, Kubernetes, Google Gemini
Responsibilities:
- Design REST APIs using FastAPI
- Build explainable candidate screening agents
"""

STRONG_CANDIDATE = {
    "candidate_id": "cand-001",
    "name": "Test Candidate A",
    "email": "private-a@example.com",
    "phone": "+91-9000000001",
    "skills": ["py", "FastAPI", "postgres", "LangChain", "LangGraph", "Docker"],
    "education": [
        {
            "degree": "B.Tech in Computer Science",
            "institution": "Sample Institute",
            "year": "2020",
            "raw_text": "B.Tech in Computer Science, Sample Institute, 2020",
        }
    ],
    "experience": [
        {
            "role": "Backend Engineer",
            "company": "Acme Corp",
            "duration": "2021 - 2025",
            "highlights": ["Built REST APIs with FastAPI and PostgreSQL"],
            "raw_text": "Backend Engineer, Acme Corp, 2021 - 2025",
        }
    ],
    "certifications": ["Google Gemini Developer Essentials"],
    "projects": [
        {
            "name": "HireWise Prototype",
            "description": "Screening workflow using LangGraph",
            "technologies": ["Python", "LangChain"],
            "raw_text": "HireWise Prototype",
        }
    ],
    "source_file_name": "synthetic_a.pdf",
    "extraction_status": "success",
    "warnings": [],
}

PARTIAL_CANDIDATE = {
    "candidate_id": "cand-002",
    "name": "Test Candidate B",
    "email": "private-b@example.com",
    "phone": "+91-9000000002",
    "skills": ["Python", "SQL", "Flask"],
    "education": ["B.Sc in Physics"],
    "experience": ["Junior Developer | 2025 - 2026 | Built internal Python scripts"],
    "source_file_name": "synthetic_b.docx",
    "extraction_status": "success",
    "warnings": [],
}

EMPTY_CANDIDATE = {
    "candidate_id": "cand-003",
    "name": None,
    "email": None,
    "phone": None,
    "skills": [],
    "education": [],
    "experience": [],
    "source_file_name": "empty.pdf",
    "extraction_status": "partial",
    "warnings": ["No selectable text extracted."],
}


class FakeValidLLM:
    """Fake LangChain Runnable returning fenced valid JSON."""

    def __init__(self) -> None:
        self.last_input = None

    def __call__(self, prompt_value):
        return self.invoke(prompt_value)

    def invoke(self, prompt_value):
        self.last_input = str(prompt_value)
        payload = {
            "summary": "Candidate aligns strongly with Python, FastAPI, PostgreSQL, LangChain, and LangGraph.",
            "strengths": ["Matches all required backend and AI skills", "Meets 3+ years experience requirement"],
            "gaps": ["Kubernetes not confirmed in provided evidence"],
            "recommendation": "strong_match",
            "recommendation_rationale": "Recommend recruiter shortlist review and technical interview.",
        }
        return SimpleNamespace(content=f"```json\n{json.dumps(payload)}\n```")


class FakeMalformedLLM:
    def __call__(self, prompt_value):
        return self.invoke(prompt_value)

    def invoke(self, _prompt_value):
        return SimpleNamespace(content="not valid json at all")


class FakeFailingLLM:
    def __call__(self, prompt_value):
        return self.invoke(prompt_value)

    def invoke(self, _prompt_value):
        raise TimeoutError("Simulated Gemini timeout")


def test_job_description_processing_extracts_all_sections():
    reqs = process_job_description({"job_id": "job-101", "description": SAMPLE_JD})
    assert reqs.title == "Backend AI Engineer"
    assert {"Python", "FastAPI", "PostgreSQL", "LangChain", "LangGraph"}.issubset(set(reqs.required_skills))
    assert {"Docker", "Kubernetes", "Google Gemini"}.issubset(set(reqs.preferred_skills))
    assert reqs.min_years_experience == 3.0
    assert "Bachelor's Degree" in reqs.education_requirements
    assert "Computer Science" in reqs.education_requirements
    assert len(reqs.responsibilities) == 2
    assert reqs.selection_criteria


def test_empty_job_description_warns_without_crashing():
    reqs = process_job_description(JobDescriptionInput(job_id="job-empty", description=""))
    assert reqs.required_skills == []
    assert any("empty" in w.lower() for w in reqs.warnings)
    assert any("no required skills" in w.lower() for w in reqs.warnings)


def test_prepare_candidate_evidence_strips_pii():
    evidence = prepare_candidate_evidence(STRONG_CANDIDATE)
    dumped = evidence.model_dump_json()
    assert "Test Candidate A" not in dumped
    assert "private-a@example.com" not in dumped
    assert "+91-9000000001" not in dumped
    assert "Python" in evidence.skills  # alias 'py' normalized
    assert "PostgreSQL" in evidence.skills  # alias 'postgres' normalized
    assert evidence.estimated_years_experience == 4.0


def test_matching_logic_and_score_repeatability():
    reqs = process_job_description({"job_id": "job-101", "description": SAMPLE_JD})
    match_1 = match_candidate_to_job(reqs, STRONG_CANDIDATE)
    match_2 = match_candidate_to_job(reqs, STRONG_CANDIDATE)
    assert match_1.score_breakdown.total_score == match_2.score_breakdown.total_score
    assert match_1.missing_skills == []
    assert "Google Gemini" in match_1.matching_preferred_skills  # matched via certification evidence
    assert "Kubernetes" in match_1.missing_preferred_skills
    assert match_1.experience_match.status == "met"
    assert match_1.education_match.status == "met"
    assert match_1.score_breakdown.total_score >= 90.0


def test_empty_candidate_reports_unknown_and_insufficient_data():
    agent = CandidateScreeningAgent(config=ScreeningConfig(requested_mode="mock"))
    result = agent.screen({"job_id": "job-101", "description": SAMPLE_JD}, EMPTY_CANDIDATE)
    assert result.model_mode == "mock"
    assert result.review_required is True
    assert result.recommendation == "insufficient_data"
    assert result.experience_match is not None and result.experience_match.status == "unknown"
    assert result.education_match is not None and result.education_match.status == "unknown"
    assert result.warnings


def test_gemini_client_live_mode_with_fake_llm_and_privacy_check():
    reqs = process_job_description({"job_id": "job-101", "description": SAMPLE_JD})
    evidence = prepare_candidate_evidence(STRONG_CANDIDATE)
    match = match_candidate_to_job(reqs, STRONG_CANDIDATE)

    fake_llm = FakeValidLLM()
    client = GeminiScreeningClient(config=ScreeningConfig(requested_mode="live", gemini_api_key="test-key"), llm=fake_llm)
    explanation, mode, warnings = client.generate_explanation(reqs, evidence, match)

    assert mode == "live"
    assert warnings == []
    assert explanation.recommendation == "strong_match"
    # Verify PII was never included in the rendered prompt
    assert fake_llm.last_input is not None
    assert "private-a@example.com" not in fake_llm.last_input
    assert "Test Candidate A" not in fake_llm.last_input
    assert "<candidate_evidence>" in fake_llm.last_input


@pytest.mark.parametrize("llm_cls", [FakeMalformedLLM, FakeFailingLLM])
def test_gemini_client_falls_back_honestly_to_mock_on_errors(llm_cls):
    reqs = process_job_description({"job_id": "job-101", "description": SAMPLE_JD})
    evidence = prepare_candidate_evidence(STRONG_CANDIDATE)
    match = match_candidate_to_job(reqs, STRONG_CANDIDATE)

    client = GeminiScreeningClient(config=ScreeningConfig(requested_mode="live", gemini_api_key="test-key"), llm=llm_cls())
    explanation, mode, warnings = client.generate_explanation(reqs, evidence, match)

    assert mode == "mock"
    assert explanation.summary
    assert any("mock" in w.lower() for w in warnings)


def test_missing_key_when_live_requested_uses_mock_with_warning():
    config = ScreeningConfig(requested_mode="live", gemini_api_key=None)
    agent = CandidateScreeningAgent(config=config)
    result = agent.screen({"job_id": "job-101", "description": SAMPLE_JD}, STRONG_CANDIDATE)
    assert result.model_mode == "mock"
    assert any("gemini_api_key" in w.lower() for w in result.warnings)


def test_langgraph_agent_batch_ranking_comparison_and_contract():
    agent = CandidateScreeningAgent(config=ScreeningConfig(requested_mode="mock"))
    summary = agent.screen_batch(
        {"job_id": "job-101", "description": SAMPLE_JD},
        [PARTIAL_CANDIDATE, STRONG_CANDIDATE],
    )
    assert summary.total_candidates == 2
    assert summary.results[0].candidate_id == "cand-001"
    assert summary.results[0].relevance_score > summary.results[1].relevance_score

    # Verify baseline 9-field API_CONTRACTS.md shape
    contract = summary.results[0].to_contract_dict()
    assert set(contract.keys()) == {
        "candidate_id",
        "job_id",
        "relevance_score",
        "matching_skills",
        "missing_skills",
        "relevant_experience",
        "explanation",
        "model_mode",
        "review_required",
    }
    assert contract["review_required"] is True

    comparison = agent.compare(
        {"job_id": "job-101", "description": SAMPLE_JD},
        [PARTIAL_CANDIDATE, STRONG_CANDIDATE],
    )
    assert comparison.items[0].rank == 1
    assert comparison.items[0].candidate_id == "cand-001"
    assert "Python" in comparison.shared_matching_skills


def test_fastapi_router_endpoints():
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    analyze_resp = client.post("/jobs/analyze", json={"job_id": "job-200", "description": SAMPLE_JD})
    assert analyze_resp.status_code == 200
    assert "FastAPI" in analyze_resp.json()["required_skills"]

    screen_resp = client.post(
        "/jobs/job-200/screen",
        json={
            "job": {"description": SAMPLE_JD},
            "candidates": [STRONG_CANDIDATE, PARTIAL_CANDIDATE],
        },
    )
    assert screen_resp.status_code == 200
    body = screen_resp.json()
    assert body["job_id"] == "job-200"
    assert body["total_candidates"] == 2
    assert body["review_required"] is True
    assert body["results"][0]["candidate_id"] == "cand-001"

    compare_resp = client.post(
        "/jobs/job-200/compare",
        json={
            "job": {"description": SAMPLE_JD},
            "candidates": [PARTIAL_CANDIDATE, STRONG_CANDIDATE],
        },
    )
    assert compare_resp.status_code == 200
    assert compare_resp.json()["items"][0]["rank"] == 1
