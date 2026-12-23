"""Deterministic candidate-job matching and transparent scoring (Task 3.1.2).

Evaluates anonymized candidate evidence against structured `JobRequirements`.
Produces matching/missing required & preferred skills, experience evaluation,
education alignment, and a repeatable 0–100 score breakdown.

Fairness guarantees:
- Ignores name, email, phone, and any protected/sensitive personal attributes.
- Never penalizes missing candidate details silently; marks `unknown`/`not_specified`
  and appends explicit warnings.
"""

from __future__ import annotations

import re
from typing import Any

from .job_processor import canonicalize_skill
from .schemas import (
    CandidateEvidence,
    EducationMatch,
    ExperienceMatch,
    JobRequirements,
    MatchFeatures,
    ScoreBreakdown,
)

# Component maximums summing to 100
REQUIRED_MAX = 55.0
PREFERRED_MAX = 15.0
EXPERIENCE_MAX = 20.0
EDUCATION_MAX = 10.0

_YEAR_RANGE_RE = re.compile(
    r"(?<!\d)(\d{4})\s*[-–—to]+\s*(\d{4}|present|current|now)",
    re.IGNORECASE,
)
_EXPLICIT_YEARS_RE = re.compile(
    r"(?<!\d)(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)",
    re.IGNORECASE,
)


def _estimate_years_from_entries(entries: list[str]) -> float | None:
    """Estimate total years of experience conservatively from duration strings."""
    total_explicit = 0.0
    found_explicit = False
    spans: list[tuple[int, int]] = []
    current_year = 2026

    for entry in entries:
        for match in _YEAR_RANGE_RE.finditer(entry):
            start = int(match.group(1))
            end_raw = match.group(2).lower()
            end = current_year if end_raw in {"present", "current", "now"} else int(end_raw)
            if 1970 <= start <= current_year and start <= end <= current_year + 1:
                spans.append((start, end))
        for match in _EXPLICIT_YEARS_RE.finditer(entry):
            years = float(match.group(1))
            if 0 < years <= 50:
                total_explicit = max(total_explicit, years)
                found_explicit = True

    if spans:
        # Merge overlapping year spans to avoid double-counting concurrent roles
        spans.sort()
        merged: list[list[int]] = [[spans[0][0], spans[0][1]]]
        for s, e in spans[1:]:
            if s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        span_total = sum(max(0.5, e - s) for s, e in merged)
        return round(max(span_total, total_explicit), 1)

    if found_explicit:
        return round(total_explicit, 1)
    return None


def prepare_candidate_evidence(candidate: dict[str, Any]) -> CandidateEvidence:
    """Extract only anonymized, job-related evidence from a CandidateProfile dict.

    Compatible with both M5's extended `CandidateProfile` (skills, education,
    experience, certifications, projects) and the baseline 10-field contract dict.
    Explicitly drops `name`, `email`, and `phone`.
    """
    candidate_id = str(candidate.get("candidate_id") or "candidate-unknown")
    extraction_status = str(candidate.get("extraction_status") or "unknown")
    warnings = list(candidate.get("warnings") or [])

    raw_skills = candidate.get("skills") or []
    skills = [canonicalize_skill(str(s)) for s in raw_skills if str(s).strip()]

    # Deduplicate skills preserving order
    seen_skills: set[str] = set()
    normalized_skills: list[str] = []
    for skill in skills:
        key = skill.lower()
        if key not in seen_skills:
            seen_skills.add(key)
            normalized_skills.append(skill)

    # Normalize education entries (supports dicts from M5 or plain strings)
    education_lines: list[str] = []
    for entry in candidate.get("education") or []:
        if isinstance(entry, dict):
            parts = [entry.get("degree"), entry.get("institution"), entry.get("year")]
            line = " — ".join(str(p).strip() for p in parts if p)
            education_lines.append(line or str(entry.get("raw_text") or "").strip())
        elif str(entry).strip():
            education_lines.append(str(entry).strip())
    education_lines = [e for e in education_lines if e]

    # Normalize experience entries (supports dicts from M5 or plain strings)
    exp_lines: list[str] = []
    exp_roles: list[str] = []
    duration_sources: list[str] = []
    for entry in candidate.get("experience") or []:
        if isinstance(entry, dict):
            role = str(entry.get("role") or "").strip()
            company = str(entry.get("company") or "").strip()
            duration = str(entry.get("duration") or "").strip()
            raw_text = str(entry.get("raw_text") or "").strip()
            highlights = [str(h).strip() for h in (entry.get("highlights") or []) if str(h).strip()]
            if role:
                exp_roles.append(role)
            if duration:
                duration_sources.append(duration)
            elif raw_text:
                duration_sources.append(raw_text)
            header = " | ".join(p for p in [role, company, duration] if p)
            summary = header
            if highlights:
                summary = f"{header}: {'; '.join(highlights)}" if header else "; ".join(highlights)
            exp_lines.append(summary or raw_text)
        elif str(entry).strip():
            text = str(entry).strip()
            exp_lines.append(text)
            duration_sources.append(text)
    exp_lines = [e for e in exp_lines if e]

    certifications = [str(c).strip() for c in (candidate.get("certifications") or []) if str(c).strip()]

    projects: list[str] = []
    for entry in candidate.get("projects") or []:
        if isinstance(entry, dict):
            name = str(entry.get("name") or "").strip()
            desc = str(entry.get("description") or "").strip()
            techs = [str(t).strip() for t in (entry.get("technologies") or []) if str(t).strip()]
            parts = [p for p in [name, desc] if p]
            if techs:
                parts.append(f"Tech: {', '.join(techs)}")
            projects.append(" — ".join(parts) or str(entry.get("raw_text") or "").strip())
        elif str(entry).strip():
            projects.append(str(entry).strip())
    projects = [p for p in projects if p]

    estimated_years = _estimate_years_from_entries(duration_sources)

    if not normalized_skills:
        warnings.append("Candidate profile contains no extracted skills.")
    if not exp_lines:
        warnings.append("Candidate profile contains no extracted experience entries.")

    return CandidateEvidence(
        candidate_id=candidate_id,
        skills=normalized_skills,
        education=education_lines,
        experience_entries=exp_lines,
        experience_roles=exp_roles,
        estimated_years_experience=estimated_years,
        certifications=certifications,
        projects=projects,
        extraction_status=extraction_status,
        warnings=warnings,
    )


def _skill_matches(required_skill: str, candidate_skill_keys: set[str], evidence_blob: str) -> bool:
    """Return True if the required skill matches a normalized candidate skill or exact evidence."""
    canon = canonicalize_skill(required_skill).lower()
    if not canon:
        return False
    if canon in candidate_skill_keys:
        return True
    # Fall back to strict boundary match in project/experience/certification evidence
    pattern = rf"(?<![a-zA-Z0-9+#]){re.escape(canon)}(?![a-zA-Z0-9+#])"
    return bool(re.search(pattern, evidence_blob, re.IGNORECASE))


def _evaluate_experience(
    job: JobRequirements,
    evidence: CandidateEvidence,
) -> tuple[ExperienceMatch, float, list[str]]:
    relevant_highlights: list[str] = []
    req_tokens = {canonicalize_skill(s).lower() for s in (job.required_skills + job.preferred_skills)}

    for exp in evidence.experience_entries:
        lowered = exp.lower()
        if any(
            re.search(rf"(?<![a-zA-Z0-9+#]){re.escape(tok)}(?![a-zA-Z0-9+#])", lowered)
            for tok in req_tokens
            if tok
        ):
            relevant_highlights.append(exp)

    if not evidence.experience_entries:
        return (
            ExperienceMatch(
                status="unknown",
                required_min_years=job.min_years_experience,
                candidate_estimated_years=None,
                relevant_highlights=[],
                notes="No experience entries were present in the candidate profile.",
            ),
            0.0,
            [],
        )

    if job.min_years_experience is None:
        # No minimum years specified: score based on presence of relevant highlights
        ratio = 1.0 if relevant_highlights else 0.6
        return (
            ExperienceMatch(
                status="not_specified",
                required_min_years=None,
                candidate_estimated_years=evidence.estimated_years_experience,
                relevant_highlights=relevant_highlights,
                notes="Job description did not specify minimum years of experience; evaluated qualitative relevance.",
            ),
            round(EXPERIENCE_MAX * ratio, 1),
            relevant_highlights,
        )

    if evidence.estimated_years_experience is None:
        # Candidate listed experience without parseable duration — do not zero out harshly
        score = EXPERIENCE_MAX * (0.6 if relevant_highlights else 0.4)
        return (
            ExperienceMatch(
                status="unknown",
                required_min_years=job.min_years_experience,
                candidate_estimated_years=None,
                relevant_highlights=relevant_highlights,
                notes=(
                    f"Job specifies {job.min_years_experience:g}+ year(s); candidate experience "
                    "duration could not be parsed reliably from resume evidence."
                ),
            ),
            round(score, 1),
            relevant_highlights,
        )

    years = evidence.estimated_years_experience
    if years >= job.min_years_experience:
        return (
            ExperienceMatch(
                status="met",
                required_min_years=job.min_years_experience,
                candidate_estimated_years=years,
                relevant_highlights=relevant_highlights,
                notes=f"Estimated {years:g} year(s) meets the {job.min_years_experience:g}+ year(s) requirement.",
            ),
            EXPERIENCE_MAX,
            relevant_highlights,
        )

    ratio = max(0.0, years / max(job.min_years_experience, 1.0))
    return (
        ExperienceMatch(
            status="partial",
            required_min_years=job.min_years_experience,
            candidate_estimated_years=years,
            relevant_highlights=relevant_highlights,
            notes=f"Estimated {years:g} year(s) is below the {job.min_years_experience:g}+ year(s) requirement.",
        ),
        round(EXPERIENCE_MAX * ratio, 1),
        relevant_highlights,
    )


def _evaluate_education(job: JobRequirements, evidence: CandidateEvidence) -> tuple[EducationMatch, float]:
    if not job.education_requirements:
        return (
            EducationMatch(
                status="not_specified",
                required=[],
                candidate_education=list(evidence.education),
                notes="Job description did not specify formal education requirements.",
            ),
            EDUCATION_MAX if evidence.education else EDUCATION_MAX * 0.5,
        )

    if not evidence.education:
        return (
            EducationMatch(
                status="unknown",
                required=list(job.education_requirements),
                candidate_education=[],
                notes="No education entries were found in the candidate profile.",
            ),
            0.0,
        )

    edu_blob = " ".join(evidence.education).lower()
    matched = 0
    for req in job.education_requirements:
        req_l = req.lower()
        if req_l in edu_blob:
            matched += 1
        elif req_l == "bachelor's degree" and re.search(
            r"\bb\.?\s?tech\b|\bb\.?\s?e\.?\b|\bb\.?\s?sc\b|\bb\.?\s?s\.?\b|\bbachelor|\bbca\b|\bm\.?\s?tech\b|\bmaster|\bph\.?\s?d\b",
            edu_blob,
        ):
            matched += 1
        elif req_l == "master's degree" and re.search(
            r"\bm\.?\s?tech\b|\bm\.?\s?sc\b|\bm\.?\s?s\.?\b|\bmaster|\bmba\b|\bmca\b|\bph\.?\s?d\b",
            edu_blob,
        ):
            matched += 1

    if matched == len(job.education_requirements):
        return (
            EducationMatch(
                status="met",
                required=list(job.education_requirements),
                candidate_education=list(evidence.education),
                notes="Candidate education satisfies all listed educational requirements.",
            ),
            EDUCATION_MAX,
        )
    if matched > 0:
        ratio = matched / len(job.education_requirements)
        return (
            EducationMatch(
                status="partial",
                required=list(job.education_requirements),
                candidate_education=list(evidence.education),
                notes=f"Candidate education matches {matched} of {len(job.education_requirements)} listed requirement(s).",
            ),
            round(EDUCATION_MAX * ratio, 1),
        )
    return (
        EducationMatch(
            status="missing",
            required=list(job.education_requirements),
            candidate_education=list(evidence.education),
            notes="Listed educational requirements were not confirmed in candidate education entries.",
        ),
        0.0,
    )


class CandidateJobMatcher:
    """Transparent, repeatable candidate-job matcher."""

    def match(self, job: JobRequirements, evidence: CandidateEvidence) -> MatchFeatures:
        candidate_skill_keys = {canonicalize_skill(s).lower() for s in evidence.skills}
        evidence_blob = " \n ".join(
            evidence.experience_entries + evidence.projects + evidence.certifications
        ).lower()

        matching_skills: list[str] = []
        missing_skills: list[str] = []
        for skill in job.required_skills:
            if _skill_matches(skill, candidate_skill_keys, evidence_blob):
                matching_skills.append(skill)
            else:
                missing_skills.append(skill)

        matching_preferred: list[str] = []
        missing_preferred: list[str] = []
        for skill in job.preferred_skills:
            if _skill_matches(skill, candidate_skill_keys, evidence_blob):
                matching_preferred.append(skill)
            else:
                missing_preferred.append(skill)

        # Component scoring
        if job.required_skills:
            req_score = round(REQUIRED_MAX * (len(matching_skills) / len(job.required_skills)), 1)
        else:
            req_score = round(REQUIRED_MAX * 0.5, 1)  # Neutral when JD omits required skills

        if job.preferred_skills:
            pref_score = round(
                PREFERRED_MAX * (len(matching_preferred) / len(job.preferred_skills)), 1
            )
        else:
            pref_score = PREFERRED_MAX  # No penalty when JD lists no preferred skills

        exp_match, exp_score, relevant_highlights = _evaluate_experience(job, evidence)
        edu_match, edu_score = _evaluate_education(job, evidence)

        total = round(min(100.0, max(0.0, req_score + pref_score + exp_score + edu_score)), 1)

        warnings = list(dict.fromkeys(job.warnings + evidence.warnings))
        if edu_match.status == "unknown":
            warnings.append("Education match is unknown due to missing candidate education entries.")
        if exp_match.status == "unknown":
            warnings.append("Experience match is unknown due to missing or unparseable duration data.")

        return MatchFeatures(
            candidate_id=evidence.candidate_id,
            job_id=job.job_id,
            matching_skills=matching_skills,
            missing_skills=missing_skills,
            matching_preferred_skills=matching_preferred,
            missing_preferred_skills=missing_preferred,
            relevant_experience=relevant_highlights,
            experience_match=exp_match,
            education_match=edu_match,
            score_breakdown=ScoreBreakdown(
                required_skills_score=req_score,
                preferred_skills_score=pref_score,
                experience_score=exp_score,
                education_score=edu_score,
                total_score=total,
            ),
            warnings=warnings,
        )


def match_candidate_to_job(job: JobRequirements, candidate: dict[str, Any]) -> MatchFeatures:
    """Convenience function accepting structured `JobRequirements` and raw candidate dict."""
    evidence = prepare_candidate_evidence(candidate)
    return CandidateJobMatcher().match(job, evidence)
