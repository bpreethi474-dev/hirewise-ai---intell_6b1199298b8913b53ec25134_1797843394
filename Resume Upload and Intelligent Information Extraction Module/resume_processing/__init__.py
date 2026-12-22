"""Resume processing and candidate information extraction module (Milestone 2 / M5).

Covers:
- 2.1.1: Safe PDF/DOCX upload validation and private storage
- 2.1.2: PDF (pypdf) and DOCX (python-docx) text extraction (no OCR)
- 2.2.1: Resume text preprocessing and section boundary preservation
- 2.2.2: Evidence-based structured JSON candidate profile extraction
"""

from .config import ResumeProcessingConfig, load_config
from .document_extractor import ExtractedDocument, extract_document_text
from .pipeline import (
    process_resume_bytes,
    process_resume_file,
    process_resume_upload_batch,
)
from .profile_extractor import extract_candidate_profile
from .schemas import (
    CandidateProfile,
    EducationEntry,
    ErrorDetail,
    ErrorResponse,
    ExperienceEntry,
    ProjectEntry,
    ResumeUploadItemResult,
    UploadBatchResponse,
)
from .text_preprocessor import (
    preprocess_resume_text,
    split_into_sections,
    wrap_untrusted_resume_text,
)
from .upload_handler import (
    UploadValidationError,
    sanitize_display_filename,
    store_validated_upload,
    validate_upload,
)

__all__ = [
    "CandidateProfile",
    "EducationEntry",
    "ErrorDetail",
    "ErrorResponse",
    "ExperienceEntry",
    "ExtractedDocument",
    "ProjectEntry",
    "ResumeProcessingConfig",
    "ResumeUploadItemResult",
    "UploadBatchResponse",
    "UploadValidationError",
    "extract_candidate_profile",
    "extract_document_text",
    "load_config",
    "preprocess_resume_text",
    "process_resume_bytes",
    "process_resume_file",
    "process_resume_upload_batch",
    "sanitize_display_filename",
    "split_into_sections",
    "store_validated_upload",
    "validate_upload",
    "wrap_untrusted_resume_text",
]
