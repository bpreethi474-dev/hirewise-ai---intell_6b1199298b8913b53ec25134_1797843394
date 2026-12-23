"""LangGraph-based candidate screening agent workflow (Task 3.2.2).

Coordinates the full screening pipeline as a stateful graph:
  parse_job_description
    -> prepare_candidate_evidence
    -> calculate_match_features
    -> generate_explanation (Gemini / LangChain or honest mock)
    -> validate_result
    -> (valid) finalize_result
    -> (invalid) safe_fallback -> finalize_result

Guarantees:
- Output conforms to `ScreeningResult` and baseline `API_CONTRACTS.md` shape.
- `review_required` is always `True`.
- `model_mode` accurately reflects `"live"` vs `"mock"`.
"""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, StateGraph

from .config import ScreeningConfig
from .gemini_client import GeminiScreeningClient, build_deterministic_explanation
from .job_processor import JobDescriptionProcessor
from .matcher import CandidateJobMatcher, prepare_candidate_evidence
from .schemas import (
    CandidateComparisonItem,
    CandidateComparisonResponse,
    CandidateEvidence,
    JobDescriptionInput,
    JobRequirements,
    LLMExplanationOutput,
    MatchFeatures,
    ModelMode,
    ScreeningResult,
    ScreeningSummaryResponse,
)


class ScreeningAgentState(TypedDict, total=False):
    """Typed state passed across LangGraph nodes."""

    job_input: JobDescriptionInput | dict[str, Any]
    candidate_input: dict[str, Any]
    job_requirements: JobRequirements
    candidate_evidence: CandidateEvidence
    match_features: MatchFeatures
    explanation_output: LLMExplanationOutput
    model_mode: ModelMode
    validation_errors: list[str]
    warnings: list[str]
    final_result: ScreeningResult


class CandidateScreeningAgent:
    """Stateful LangGraph agent orchestrating end-to-end candidate screening."""

    def __init__(
        self,
        config: ScreeningConfig | None = None,
        llm: Any | None = None,
    ) -> None:
        self.config = config or ScreeningConfig.from_env()
        self.job_processor = JobDescriptionProcessor()
        self.matcher = CandidateJobMatcher()
        self.gemini_client = GeminiScreeningClient(config=self.config, llm=llm)
        self._graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(ScreeningAgentState)

        workflow.add_node("parse_job_description", self._node_parse_job_description)
        workflow.add_node("prepare_candidate_evidence", self._node_prepare_candidate_evidence)
        workflow.add_node("calculate_match_features", self._node_calculate_match_features)
        workflow.add_node("generate_explanation", self._node_generate_explanation)
        workflow.add_node("validate_result", self._node_validate_result)
        workflow.add_node("safe_fallback", self._node_safe_fallback)
        workflow.add_node("finalize_result", self._node_finalize_result)

        workflow.set_entry_point("parse_job_description")
        workflow.add_edge("parse_job_description", "prepare_candidate_evidence")
        workflow.add_edge("prepare_candidate_evidence", "calculate_match_features")
        workflow.add_edge("calculate_match_features", "generate_explanation")
        workflow.add_edge("generate_explanation", "validate_result")
        workflow.add_conditional_edges(
            "validate_result",
            self._route_after_validation,
            {
                "valid": "finalize_result",
                "invalid": "safe_fallback",
            },
        )
        workflow.add_edge("safe_fallback", "finalize_result")
        workflow.add_edge("finalize_result", END)

        return workflow.compile()

    def _node_parse_job_description(self, state: ScreeningAgentState) -> dict[str, Any]:
        job_reqs = self.job_processor.process(state["job_input"])
        return {"job_requirements": job_reqs}

    def _node_prepare_candidate_evidence(self, state: ScreeningAgentState) -> dict[str, Any]:
        evidence = prepare_candidate_evidence(state["candidate_input"])
        return {"candidate_evidence": evidence}

    def _node_calculate_match_features(self, state: ScreeningAgentState) -> dict[str, Any]:
        match = self.matcher.match(state["job_requirements"], state["candidate_evidence"])
        return {
            "match_features": match,
            "warnings": list(match.warnings),
        }

    def _node_generate_explanation(self, state: ScreeningAgentState) -> dict[str, Any]:
        explanation, mode, llm_warnings = self.gemini_client.generate_explanation(
            state["job_requirements"],
            state["candidate_evidence"],
            state["match_features"],
        )
        combined_warnings = list(dict.fromkeys(state.get("warnings", []) + llm_warnings))
        return {
            "explanation_output": explanation,
            "model_mode": mode,
            "warnings": combined_warnings,
        }

    def _node_validate_result(self, state: ScreeningAgentState) -> dict[str, Any]:
        errors: list[str] = []
        match = state.get("match_features")
        explanation = state.get("explanation_output")
        mode = state.get("model_mode")

        if match is None:
            errors.append("Missing match_features.")
        else:
            score = match.score_breakdown.total_score
            if not (0.0 <= score <= 100.0):
                errors.append(f"Relevance score out of bounds: {score}")

        if explanation is None:
            errors.append("Missing explanation_output.")
        elif not explanation.summary.strip():
            errors.append("Explanation summary is empty.")

        if mode not in {"live", "mock"}:
            errors.append(f"Invalid model_mode: {mode}")

        return {"validation_errors": errors}

    def _route_after_validation(self, state: ScreeningAgentState) -> Literal["valid", "invalid"]:
        return "invalid" if state.get("validation_errors") else "valid"

    def _node_safe_fallback(self, state: ScreeningAgentState) -> dict[str, Any]:
        fallback = build_deterministic_explanation(
            state["job_requirements"],
            state["candidate_evidence"],
            state["match_features"],
        )
        warnings = list(state.get("warnings", []))
        for err in state.get("validation_errors", []):
            warnings.append(f"Validation fallback triggered: {err}")
        return {
            "explanation_output": fallback,
            "model_mode": "mock",
            "warnings": list(dict.fromkeys(warnings)),
        }

    def _node_finalize_result(self, state: ScreeningAgentState) -> dict[str, Any]:
        match = state["match_features"]
        explanation = state["explanation_output"]
        mode: ModelMode = state.get("model_mode", "mock")
        warnings = list(dict.fromkeys(state.get("warnings", [])))

        result = ScreeningResult(
            candidate_id=match.candidate_id,
            job_id=match.job_id,
            relevance_score=match.score_breakdown.total_score,
            matching_skills=match.matching_skills,
            missing_skills=match.missing_skills,
            relevant_experience=match.relevant_experience,
            explanation=explanation.summary,
            model_mode=mode,
            review_required=True,
            matching_preferred_skills=match.matching_preferred_skills,
            missing_preferred_skills=match.missing_preferred_skills,
            recommendation=explanation.recommendation,
            recommendation_rationale=explanation.recommendation_rationale,
            strengths=explanation.strengths,
            gaps=explanation.gaps,
            score_breakdown=match.score_breakdown,
            experience_match=match.experience_match,
            education_match=match.education_match,
            warnings=warnings,
        )
        return {"final_result": result}

    def screen(
        self,
        job: JobDescriptionInput | dict[str, Any],
        candidate: dict[str, Any],
    ) -> ScreeningResult:
        """Execute the LangGraph workflow for a single candidate."""
        output_state = self._graph.invoke(
            {
                "job_input": job,
                "candidate_input": candidate,
            }
        )
        return output_state["final_result"]

    def screen_batch(
        self,
        job: JobDescriptionInput | dict[str, Any],
        candidates: list[dict[str, Any]],
    ) -> ScreeningSummaryResponse:
        """Screen multiple candidates and return ranked results (descending score)."""
        results = [self.screen(job, cand) for cand in candidates]
        results.sort(key=lambda r: r.relevance_score, reverse=True)
        job_id = job.job_id if isinstance(job, JobDescriptionInput) else str(job.get("job_id", "job-unspecified"))
        batch_mode: ModelMode = "live" if results and all(r.model_mode == "live" for r in results) else "mock"
        return ScreeningSummaryResponse(
            job_id=job_id,
            total_candidates=len(results),
            model_mode=batch_mode,
            review_required=True,
            results=results,
        )

    def compare(
        self,
        job: JobDescriptionInput | dict[str, Any],
        candidates: list[dict[str, Any]],
    ) -> CandidateComparisonResponse:
        """Produce a side-by-side ranked comparison across multiple candidates."""
        summary = self.screen_batch(job, candidates)
        items: list[CandidateComparisonItem] = []
        skill_sets: list[set[str]] = []

        for idx, res in enumerate(summary.results, start=1):
            skill_sets.append(set(res.matching_skills))
            items.append(
                CandidateComparisonItem(
                    rank=idx,
                    candidate_id=res.candidate_id,
                    relevance_score=res.relevance_score,
                    recommendation=res.recommendation,
                    matching_skills=res.matching_skills,
                    missing_skills=res.missing_skills,
                    matching_preferred_skills=res.matching_preferred_skills,
                    explanation=res.explanation,
                    model_mode=res.model_mode,
                    review_required=True,
                )
            )

        shared_skills = sorted(set.intersection(*skill_sets)) if len(skill_sets) > 1 else []
        return CandidateComparisonResponse(
            job_id=summary.job_id,
            model_mode=summary.model_mode,
            review_required=True,
            shared_matching_skills=shared_skills,
            items=items,
        )


def screen_candidate(
    job: JobDescriptionInput | dict[str, Any],
    candidate: dict[str, Any],
    config: ScreeningConfig | None = None,
) -> ScreeningResult:
    """Convenience function to screen one candidate using the LangGraph agent."""
    return CandidateScreeningAgent(config=config).screen(job, candidate)


def screen_candidates(
    job: JobDescriptionInput | dict[str, Any],
    candidates: list[dict[str, Any]],
    config: ScreeningConfig | None = None,
) -> ScreeningSummaryResponse:
    """Convenience function to screen and rank a batch of candidates."""
    return CandidateScreeningAgent(config=config).screen_batch(job, candidates)
