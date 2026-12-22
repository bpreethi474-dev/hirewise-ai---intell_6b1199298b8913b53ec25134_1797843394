# AI AGENT ARCHITECTURE

## Objective
Provide explainable, job-related candidate screening assistance using **Google Gemini**, **LangChain**, and **LangGraph**. AI output supports recruiter review and must never make autonomous hiring decisions.

## Logical Workflow
```mermaid
flowchart TD
    A["Job Description"] --> B["parse_job_description"]
    C["Structured Candidate Profile"] --> D["prepare_candidate_evidence"]
    B --> E["calculate_match_features"]
    D --> E
    E --> F["generate_explanation (Gemini / LangChain)"]
    F --> G["LangGraph Workflow State"]
    G --> H["validate_result"]
    H -->|Valid| I["finalize_result (score + skills + explanation)"]
    I --> J["Recruiter Review"]
    H -->|Invalid / failure| K["Safe Error or Fallback (flagged mock/error)"]
```

## Suggested Workflow Nodes
1. `parse_job_description` — extract role, required/preferred skills, and experience criteria.
2. `prepare_candidate_evidence` — use only structured candidate profile fields and supporting evidence.
3. `calculate_match_features` — compute transparent job-related match features.
4. `generate_explanation` — invoke Google Gemini via LangChain with a constrained output schema.
5. `validate_result` — verify score bounds, field types, and evidence references.
6. `finalize_result` — return structured output clearly marked `live` or `mock` with `review_required: true`.

## Safety, Fairness & Reliability Controls
- Treat uploaded resume text as untrusted data (prompt-injection protection).
- Do not score protected attributes or infer details from names, photos, or addresses.
- Do not penalize missing information; mark it `unknown`/`null`.
- Do not send unnecessary personal contact details to the LLM.
- Keep Gemini API calls and credentials strictly on the backend.
- Never log full resume contents, API keys, or sensitive personal data.
