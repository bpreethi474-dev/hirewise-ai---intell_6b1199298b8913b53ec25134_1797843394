"""SQLite persistence layer aligned with `DATABASE_SCHEMA.md` logical entities.

Stores:
- `jobs`
- `candidates`
- `resumes`
- `candidate_profiles`
- `screening_results`

Never exposes raw server filesystem paths to API clients.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class HireWiseDatabase:
    """Lightweight SQLite repository for HireWise AI."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    required_skills TEXT NOT NULL DEFAULT '[]',
                    preferred_skills TEXT NOT NULL DEFAULT '[]',
                    education_requirements TEXT NOT NULL DEFAULT '[]',
                    experience_requirements TEXT,
                    min_years_experience REAL,
                    responsibilities TEXT NOT NULL DEFAULT '[]',
                    selection_criteria TEXT NOT NULL DEFAULT '[]',
                    warnings TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS candidates (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    email TEXT,
                    phone TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS resumes (
                    id TEXT PRIMARY KEY,
                    candidate_id TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    storage_reference TEXT,
                    file_type TEXT,
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    content_hash TEXT,
                    extraction_status TEXT NOT NULL DEFAULT 'success',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS candidate_profiles (
                    id TEXT PRIMARY KEY,
                    candidate_id TEXT NOT NULL UNIQUE,
                    skills TEXT NOT NULL DEFAULT '[]',
                    education TEXT NOT NULL DEFAULT '[]',
                    experience TEXT NOT NULL DEFAULT '[]',
                    certifications TEXT NOT NULL DEFAULT '[]',
                    projects TEXT NOT NULL DEFAULT '[]',
                    extraction_mode TEXT NOT NULL DEFAULT 'deterministic',
                    extraction_warnings TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS screening_results (
                    id TEXT PRIMARY KEY,
                    candidate_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    relevance_score REAL NOT NULL,
                    matching_skills TEXT NOT NULL DEFAULT '[]',
                    missing_skills TEXT NOT NULL DEFAULT '[]',
                    matching_preferred_skills TEXT NOT NULL DEFAULT '[]',
                    missing_preferred_skills TEXT NOT NULL DEFAULT '[]',
                    relevant_experience TEXT NOT NULL DEFAULT '[]',
                    explanation TEXT NOT NULL,
                    recommendation TEXT NOT NULL DEFAULT 'needs_review',
                    recommendation_rationale TEXT NOT NULL DEFAULT '',
                    strengths TEXT NOT NULL DEFAULT '[]',
                    gaps TEXT NOT NULL DEFAULT '[]',
                    score_breakdown TEXT,
                    experience_match TEXT,
                    education_match TEXT,
                    warnings TEXT NOT NULL DEFAULT '[]',
                    model_mode TEXT NOT NULL DEFAULT 'mock',
                    review_required INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE(candidate_id, job_id),
                    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
                );
                """
            )

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def get_counts(self) -> dict[str, int]:
        with self._connect() as conn:
            jobs = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            candidates = conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
            resumes = conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0]
            results = conn.execute("SELECT COUNT(*) FROM screening_results").fetchone()[0]
        return {
            "jobs": int(jobs),
            "candidates": int(candidates),
            "resumes": int(resumes),
            "screening_results": int(results),
        }

    # --- Candidates & Resumes ---

    def save_candidate_from_upload(
        self,
        profile_dict: dict[str, Any],
        *,
        original_filename: str,
        storage_reference: str | None = None,
        file_type: str | None = None,
        size_bytes: int = 0,
        content_hash: str | None = None,
    ) -> dict[str, Any]:
        now = _utc_now_iso()
        candidate_id = str(profile_dict.get("candidate_id") or f"cand-{uuid.uuid4().hex[:12]}")
        resume_id = f"res-{uuid.uuid4().hex[:12]}"
        profile_id = f"prof-{uuid.uuid4().hex[:12]}"

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id, created_at FROM candidates WHERE id = ?", (candidate_id,)
            ).fetchone()
            created_at = existing["created_at"] if existing else now

            if existing:
                conn.execute(
                    """
                    UPDATE candidates
                    SET name = ?, email = ?, phone = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        profile_dict.get("name"),
                        profile_dict.get("email"),
                        profile_dict.get("phone"),
                        now,
                        candidate_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO candidates (id, name, email, phone, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        candidate_id,
                        profile_dict.get("name"),
                        profile_dict.get("email"),
                        profile_dict.get("phone"),
                        created_at,
                        now,
                    ),
                )

            conn.execute(
                """
                INSERT INTO resumes (
                    id, candidate_id, original_filename, storage_reference,
                    file_type, size_bytes, content_hash, extraction_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resume_id,
                    candidate_id,
                    original_filename,
                    storage_reference,
                    file_type,
                    size_bytes,
                    content_hash,
                    str(profile_dict.get("extraction_status", "success")),
                    now,
                ),
            )

            conn.execute(
                """
                INSERT INTO candidate_profiles (
                    id, candidate_id, skills, education, experience,
                    certifications, projects, extraction_mode,
                    extraction_warnings, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    skills = excluded.skills,
                    education = excluded.education,
                    experience = excluded.experience,
                    certifications = excluded.certifications,
                    projects = excluded.projects,
                    extraction_mode = excluded.extraction_mode,
                    extraction_warnings = excluded.extraction_warnings,
                    updated_at = excluded.updated_at
                """,
                (
                    profile_id,
                    candidate_id,
                    json.dumps(profile_dict.get("skills", [])),
                    json.dumps(profile_dict.get("education", [])),
                    json.dumps(profile_dict.get("experience", [])),
                    json.dumps(profile_dict.get("certifications", [])),
                    json.dumps(profile_dict.get("projects", [])),
                    str(profile_dict.get("extraction_mode", "deterministic")),
                    json.dumps(profile_dict.get("warnings", [])),
                    now,
                ),
            )

        record = self.get_candidate(candidate_id)
        return record or {}

    def _row_to_candidate(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "candidate_id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "phone": row["phone"],
            "skills": json.loads(row["skills"] or "[]"),
            "education": json.loads(row["education"] or "[]"),
            "experience": json.loads(row["experience"] or "[]"),
            "certifications": json.loads(row["certifications"] or "[]"),
            "projects": json.loads(row["projects"] or "[]"),
            "source_file_name": row["original_filename"] or "unknown",
            "file_type": row["file_type"],
            "extraction_status": row["extraction_status"] or "unknown",
            "extraction_mode": row["extraction_mode"] or "deterministic",
            "warnings": json.loads(row["extraction_warnings"] or "[]"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def list_candidates(self) -> list[dict[str, Any]]:
        query = """
            SELECT
                c.id, c.name, c.email, c.phone, c.created_at, c.updated_at,
                p.skills, p.education, p.experience, p.certifications,
                p.projects, p.extraction_mode, p.extraction_warnings,
                r.original_filename, r.file_type, r.extraction_status
            FROM candidates c
            LEFT JOIN candidate_profiles p ON p.candidate_id = c.id
            LEFT JOIN resumes r ON r.id = (
                SELECT r2.id FROM resumes r2
                WHERE r2.candidate_id = c.id
                ORDER BY r2.created_at DESC LIMIT 1
            )
            ORDER BY c.updated_at DESC
        """
        with self._connect() as conn:
            rows = conn.execute(query).fetchall()
        return [self._row_to_candidate(row) for row in rows]

    def get_candidate(self, candidate_id: str) -> dict[str, Any] | None:
        query = """
            SELECT
                c.id, c.name, c.email, c.phone, c.created_at, c.updated_at,
                p.skills, p.education, p.experience, p.certifications,
                p.projects, p.extraction_mode, p.extraction_warnings,
                r.original_filename, r.file_type, r.extraction_status
            FROM candidates c
            LEFT JOIN candidate_profiles p ON p.candidate_id = c.id
            LEFT JOIN resumes r ON r.id = (
                SELECT r2.id FROM resumes r2
                WHERE r2.candidate_id = c.id
                ORDER BY r2.created_at DESC LIMIT 1
            )
            WHERE c.id = ?
        """
        with self._connect() as conn:
            row = conn.execute(query, (candidate_id,)).fetchone()
        return self._row_to_candidate(row) if row else None

    def get_candidates_by_ids(self, candidate_ids: list[str]) -> list[dict[str, Any]]:
        if not candidate_ids:
            return []
        result: list[dict[str, Any]] = []
        for cid in candidate_ids:
            rec = self.get_candidate(cid)
            if rec is not None:
                result.append(rec)
        return result

    def delete_candidate(self, candidate_id: str) -> bool:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM screening_results WHERE candidate_id = ?", (candidate_id,)
            )
            cur = conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
        return cur.rowcount > 0

    def get_existing_content_hashes(self) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT content_hash FROM resumes WHERE content_hash IS NOT NULL"
            ).fetchall()
        return {str(row["content_hash"]) for row in rows if row["content_hash"]}

    # --- Jobs ---

    def _row_to_job(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "job_id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "required_skills": json.loads(row["required_skills"] or "[]"),
            "preferred_skills": json.loads(row["preferred_skills"] or "[]"),
            "education_requirements": json.loads(row["education_requirements"] or "[]"),
            "experience_requirements": row["experience_requirements"],
            "min_years_experience": row["min_years_experience"],
            "responsibilities": json.loads(row["responsibilities"] or "[]"),
            "selection_criteria": json.loads(row["selection_criteria"] or "[]"),
            "warnings": json.loads(row["warnings"] or "[]"),
            "screened_count": int(row["screened_count"]) if "screened_count" in row.keys() else 0,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def create_job(self, data: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now_iso()
        job_id = str(data.get("job_id") or f"job-{uuid.uuid4().hex[:8]}")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, title, description, required_skills, preferred_skills,
                    education_requirements, experience_requirements, min_years_experience,
                    responsibilities, selection_criteria, warnings, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    data["title"],
                    data["description"],
                    json.dumps(data.get("required_skills", [])),
                    json.dumps(data.get("preferred_skills", [])),
                    json.dumps(data.get("education_requirements", [])),
                    data.get("experience_requirements"),
                    data.get("min_years_experience"),
                    json.dumps(data.get("responsibilities", [])),
                    json.dumps(data.get("selection_criteria", [])),
                    json.dumps(data.get("warnings", [])),
                    now,
                    now,
                ),
            )
        return self.get_job(job_id) or {}

    def list_jobs(self) -> list[dict[str, Any]]:
        query = """
            SELECT j.*,
                   (SELECT COUNT(*) FROM screening_results sr WHERE sr.job_id = j.id) AS screened_count
            FROM jobs j
            ORDER BY j.updated_at DESC
        """
        with self._connect() as conn:
            rows = conn.execute(query).fetchall()
        return [self._row_to_job(row) for row in rows]

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        query = """
            SELECT j.*,
                   (SELECT COUNT(*) FROM screening_results sr WHERE sr.job_id = j.id) AS screened_count
            FROM jobs j
            WHERE j.id = ?
        """
        with self._connect() as conn:
            row = conn.execute(query, (job_id,)).fetchone()
        return self._row_to_job(row) if row else None

    def update_job(self, job_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_job(job_id)
        if existing is None:
            return None

        merged = {**existing, **updates}
        now = _utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET title = ?, description = ?, required_skills = ?, preferred_skills = ?,
                    education_requirements = ?, experience_requirements = ?,
                    min_years_experience = ?, responsibilities = ?, selection_criteria = ?,
                    warnings = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    merged["title"],
                    merged["description"],
                    json.dumps(merged.get("required_skills", [])),
                    json.dumps(merged.get("preferred_skills", [])),
                    json.dumps(merged.get("education_requirements", [])),
                    merged.get("experience_requirements"),
                    merged.get("min_years_experience"),
                    json.dumps(merged.get("responsibilities", [])),
                    json.dumps(merged.get("selection_criteria", [])),
                    json.dumps(merged.get("warnings", [])),
                    now,
                    job_id,
                ),
            )
        return self.get_job(job_id)

    def delete_job(self, job_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        return cur.rowcount > 0

    # --- Screening Results ---

    def save_screening_result(self, result_dict: dict[str, Any]) -> None:
        now = _utc_now_iso()
        res_id = f"scr-{uuid.uuid4().hex[:12]}"
        job_id = str(result_dict["job_id"])
        candidate_id = str(result_dict["candidate_id"])

        with self._connect() as conn:
            job_exists = conn.execute("SELECT 1 FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if not job_exists:
                return
            conn.execute(
                """
                INSERT INTO screening_results (
                    id, candidate_id, job_id, relevance_score,
                    matching_skills, missing_skills,
                    matching_preferred_skills, missing_preferred_skills,
                    relevant_experience, explanation, recommendation,
                    recommendation_rationale, strengths, gaps,
                    score_breakdown, experience_match, education_match,
                    warnings, model_mode, review_required, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                ON CONFLICT(candidate_id, job_id) DO UPDATE SET
                    relevance_score = excluded.relevance_score,
                    matching_skills = excluded.matching_skills,
                    missing_skills = excluded.missing_skills,
                    matching_preferred_skills = excluded.matching_preferred_skills,
                    missing_preferred_skills = excluded.missing_preferred_skills,
                    relevant_experience = excluded.relevant_experience,
                    explanation = excluded.explanation,
                    recommendation = excluded.recommendation,
                    recommendation_rationale = excluded.recommendation_rationale,
                    strengths = excluded.strengths,
                    gaps = excluded.gaps,
                    score_breakdown = excluded.score_breakdown,
                    experience_match = excluded.experience_match,
                    education_match = excluded.education_match,
                    warnings = excluded.warnings,
                    model_mode = excluded.model_mode,
                    review_required = 1,
                    created_at = excluded.created_at
                """,
                (
                    res_id,
                    candidate_id,
                    job_id,
                    float(result_dict.get("relevance_score", 0.0)),
                    json.dumps(result_dict.get("matching_skills", [])),
                    json.dumps(result_dict.get("missing_skills", [])),
                    json.dumps(result_dict.get("matching_preferred_skills", [])),
                    json.dumps(result_dict.get("missing_preferred_skills", [])),
                    json.dumps(result_dict.get("relevant_experience", [])),
                    str(result_dict.get("explanation", "")),
                    str(result_dict.get("recommendation", "needs_review")),
                    str(result_dict.get("recommendation_rationale", "")),
                    json.dumps(result_dict.get("strengths", [])),
                    json.dumps(result_dict.get("gaps", [])),
                    json.dumps(result_dict.get("score_breakdown"))
                    if result_dict.get("score_breakdown") is not None
                    else None,
                    json.dumps(result_dict.get("experience_match"))
                    if result_dict.get("experience_match") is not None
                    else None,
                    json.dumps(result_dict.get("education_match"))
                    if result_dict.get("education_match") is not None
                    else None,
                    json.dumps(result_dict.get("warnings", [])),
                    str(result_dict.get("model_mode", "mock")),
                    now,
                ),
            )

    def get_screening_results(self, job_id: str) -> list[dict[str, Any]]:
        query = """
            SELECT sr.*,
                   c.name AS candidate_name,
                   (SELECT r.original_filename FROM resumes r
                    WHERE r.candidate_id = sr.candidate_id
                    ORDER BY r.created_at DESC LIMIT 1) AS source_file_name
            FROM screening_results sr
            LEFT JOIN candidates c ON c.id = sr.candidate_id
            WHERE sr.job_id = ?
            ORDER BY sr.relevance_score DESC, sr.created_at DESC
        """
        with self._connect() as conn:
            rows = conn.execute(query, (job_id,)).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            results.append(
                {
                    "candidate_id": row["candidate_id"],
                    "job_id": row["job_id"],
                    "relevance_score": float(row["relevance_score"]),
                    "matching_skills": json.loads(row["matching_skills"] or "[]"),
                    "missing_skills": json.loads(row["missing_skills"] or "[]"),
                    "matching_preferred_skills": json.loads(
                        row["matching_preferred_skills"] or "[]"
                    ),
                    "missing_preferred_skills": json.loads(
                        row["missing_preferred_skills"] or "[]"
                    ),
                    "relevant_experience": json.loads(row["relevant_experience"] or "[]"),
                    "explanation": row["explanation"],
                    "recommendation": row["recommendation"],
                    "recommendation_rationale": row["recommendation_rationale"],
                    "strengths": json.loads(row["strengths"] or "[]"),
                    "gaps": json.loads(row["gaps"] or "[]"),
                    "score_breakdown": json.loads(row["score_breakdown"])
                    if row["score_breakdown"]
                    else None,
                    "experience_match": json.loads(row["experience_match"])
                    if row["experience_match"]
                    else None,
                    "education_match": json.loads(row["education_match"])
                    if row["education_match"]
                    else None,
                    "warnings": json.loads(row["warnings"] or "[]"),
                    "model_mode": row["model_mode"],
                    "review_required": True,
                    "candidate_name": row["candidate_name"],
                    "source_file_name": row["source_file_name"],
                    "screened_at": row["created_at"],
                }
            )
        return results
