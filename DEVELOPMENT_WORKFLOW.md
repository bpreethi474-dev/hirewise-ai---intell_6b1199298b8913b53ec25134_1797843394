# DEVELOPMENT WORKFLOW

## Contract-First Approach
Before parallel implementation across M2, M3, and M5, agree on:
- Candidate profile schema (proposed by M5)
- Job requirement & screening result schemas (proposed by M2)
- API routes, HTTP methods, and error response shape (coordinated by M3)
- File upload limits and accepted MIME types
- Environment variable names (`.env.example` maintained by M4)

## Dependency Flow
```mermaid
flowchart TD
    A["1.1 Requirements - M4"] --> B["1.2 Architecture and setup - M4"]
    B --> C["Shared candidate/API contracts"]
    C --> D["2.1 Upload and parsing - M5"]
    C --> E["3.1 Job analysis and matching - M2"]
    D --> F["2.2 Candidate profile extraction - M5"]
    F --> G["3.2 Gemini and LangGraph screening - M2"]
    E --> G
    C --> H["4.1 FastAPI services - M3"]
    C --> I["4.2 Frontend - M3"]
    G --> J["4.3 Dashboard/API integration - M3"]
    H --> J
    I --> J
    D --> K["5.1-5.3 Integration/testing/deployment - M1"]
    G --> K
    J --> K
```

## Two-Week Plan
- **Week 1:** M4 (requirements/architecture/setup), M5 (resume processing), M2 (AI screening)
- **Week 2:** M3 (backend/frontend/integration), M1 (integration/testing/deployment/demo)

## Mock Policy
When an upstream module is unavailable, use a contract-compatible mock, label it clearly in UI/logs/API (`"model_mode": "mock"`), and never report mock output as live AI output.
