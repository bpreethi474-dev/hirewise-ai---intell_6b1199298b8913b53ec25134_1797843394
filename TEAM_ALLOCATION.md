# TEAM ALLOCATION

| Member | Primary Module | Task IDs | Expected Output |
| :--- | :--- | :--- | :--- |
| M1 — Preethi B | Integration, testing, deployment | 5.1–5.3 | Integrated workflow, test evidence, deployment/demo package |
| M2 — `ramyabasappadt63` | AI screening | 3.1–3.2 | JD analysis, matching, Gemini/LangChain/LangGraph workflow |
| M3 — `anu.svns2007` | Backend and frontend | 4.1–4.3 | FastAPI APIs, React dashboard and integration |
| M4 — `chitrabodimalla2006` | Requirements and architecture | 1.1–1.2 | Scope, requirements, architecture and environment guide |
| M5 — `gajulapadmavathi19` | Resume processing | 2.1–2.2 | PDF/DOCX upload, parsing and structured candidate profiles |

## Ownership Boundaries
- **Requirements & architecture docs:** M4 owns (all review)
- **Resume parsing & profile extraction:** M5 owns (M2/M3 agree on schema)
- **Job analysis & AI screening:** M2 owns (M3 agrees on API interface)
- **FastAPI & React frontend:** M3 owns (M2/M5 supply service interfaces)
- **Integration, tests & deployment:** M1 owns (all supply evidence)
- **Shared API contract:** M3 coordinates
- **Shared candidate profile schema:** M5 proposes
- **Shared progress file:** M1 coordinates (members update only their own rows)
