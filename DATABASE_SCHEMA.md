# DATABASE SCHEMA — LOGICAL ENTITIES (INSPECT & AGREE BEFORE CHANGES)

> Status: **Proposed logical entities**. Database engine is not finalized in the project brief. SQLite is a candidate for local development if the team approves.

## Entities
- **Job**: `id`, `title`, `description`, `required_skills`, `preferred_skills`, `experience_requirements`, `created_at`, `updated_at`
- **Candidate**: `id`, `name` (nullable), `email` (nullable), `phone` (nullable), `created_at`, `updated_at`
- **Resume**: `id`, `candidate_id`, `original_filename`, `storage_reference`, `file_type`, `extraction_status`, `created_at`
- **CandidateProfile**: `id`, `candidate_id`, `skills`, `education`, `experience`, `extraction_warnings`, `updated_at`
- **ScreeningResult**: `id`, `candidate_id`, `job_id`, `relevance_score`, `matching_skills`, `missing_skills`, `explanation`, `model_mode`, `created_at`

## Relationship Sketch
```mermaid
erDiagram
    CANDIDATE ||--o{ RESUME : has
    CANDIDATE ||--o| CANDIDATE_PROFILE : has
    CANDIDATE ||--o{ SCREENING_RESULT : receives
    JOB ||--o{ SCREENING_RESULT : evaluates
```
