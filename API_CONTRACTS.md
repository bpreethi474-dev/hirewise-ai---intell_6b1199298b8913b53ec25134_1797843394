# API CONTRACTS — PROPOSED, VERIFY AGAINST REPOSITORY

> Status: **Proposed starting point** (no backend routes exist in the starter repo yet). M3 coordinates final API contracts with M2 and M5 before integration.

## Proposed Operations
| Capability | Suggested Method / Path | Owner |
| :--- | :--- | :--- |
| Upload resumes | `POST /resumes/upload` | M3 + M5 |
| List candidates | `GET /candidates` | M3 |
| Get candidate | `GET /candidates/{candidate_id}` | M3 |
| Create job | `POST /jobs` | M3 |
| List jobs | `GET /jobs` | M3 |
| Get job | `GET /jobs/{job_id}` | M3 |
| Screen candidates for job | `POST /jobs/{job_id}/screen` | M2 + M3 |
| Get screening results | `GET /jobs/{job_id}/results` | M3 |
| Compare candidates | `POST /jobs/{job_id}/compare` | M2 + M3 |

## Proposed Candidate Profile Shape
```json
{
  "candidate_id": "string-or-integer",
  "name": null,
  "email": null,
  "phone": null,
  "skills": [],
  "education": [],
  "experience": [],
  "source_file_name": "resume.pdf",
  "extraction_status": "success",
  "warnings": []
}
```

## Proposed Screening Result Shape
```json
{
  "candidate_id": "string-or-integer",
  "job_id": "string-or-integer",
  "relevance_score": 0,
  "matching_skills": [],
  "missing_skills": [],
  "relevant_experience": [],
  "explanation": "Evidence-based summary",
  "model_mode": "live-or-mock",
  "review_required": true
}
```

## Proposed Error Shape
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "A clear user-facing explanation",
    "details": []
  }
}
```
