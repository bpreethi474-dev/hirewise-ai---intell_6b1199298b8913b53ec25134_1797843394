"""Typed Pydantic schemas for Milestone 2 resume processing.

Preserves all fields from the proposed `API_CONTRACTS.md` Candidate Profile
and Error shapes. Adds `certifications` and `projects` (requested in Task 2.2.2)
as documented proposed extensions for coordination with M2 and M3.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ExtractionStatus = Literal["success", "partial", "failed"]
UploadStatus = Literal["success", "partial", "error"]
SupportedFileType = Literal["pdf", "docx"]


class ErrorDetail(BaseModel):
    """Stable error payload matching `API_CONTRACTS.md`."""

    code: str
    message: str
    details: list[str] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    """Top-level error wrapper matching `API_CONTRACTS.md`."""

    error: ErrorDetail


class EducationEntry(BaseModel):
    """Structured education record with traceable source evidence."""

    degree: str | None = None
    institution: str | None = None
    year: str | None = None
    gpa: str | None = None
    raw_text: str


class ExperienceEntry(BaseModel):
    """Structured professional experience entry with traceable source evidence."""

    role: str | None = None
    company: str | None = None
    duration: str | None = None
    highlights: list[str] = Field(default_factory=list)
    raw_text: str


class ProjectEntry(BaseModel):
    """Structured project entry with traceable source evidence (proposed extension)."""

    name: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    raw_text: str


class CandidateProfile(BaseModel):
    """Normalized candidate profile produced from a parsed resume.

    Core fields match `API_CONTRACTS.md` verbatim:
    `candidate_id`, `name`, `email`, `phone`, `skills`, `education`,
    `experience`, `source_file_name`, `extraction_status`, `warnings`.

    Proposed extensions for Task 2.2.2 (coordinate with M2 & M3 before locking):
    `certifications`, `projects`, `extraction_mode`.
    """

    candidate_id: str
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    source_file_name: str
    extraction_status: ExtractionStatus
    extraction_mode: Literal["deterministic"] = "deterministic"
    warnings: list[str] = Field(default_factory=list)

    def to_contract_dict(self) -> dict[str, Any]:
        """Return the baseline 10-field dictionary from `API_CONTRACTS.md`."""
        return {
            "candidate_id": self.candidate_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "skills": list(self.skills),
            "education": [entry.model_dump() for entry in self.education],
            "experience": [entry.model_dump() for entry in self.experience],
            "source_file_name": self.source_file_name,
            "extraction_status": self.extraction_status,
            "warnings": list(self.warnings),
        }


class ResumeUploadItemResult(BaseModel):
    """Per-file processing result returned for single or bulk uploads.

    Never exposes raw absolute server filesystem paths or full raw resume text.
    """

    filename: str
    status: UploadStatus
    file_type: SupportedFileType | None = None
    size_bytes: int = 0
    storage_reference: str | None = None
    content_hash: str | None = None
    is_duplicate: bool = False
    profile: CandidateProfile | None = None
    warnings: list[str] = Field(default_factory=list)
    error: ErrorDetail | None = None


class UploadBatchResponse(BaseModel):
    """Response payload for single or bulk resume upload processing."""

    total_files: int
    succeeded: int
    partial: int
    failed: int
    results: list[ResumeUploadItemResult]
