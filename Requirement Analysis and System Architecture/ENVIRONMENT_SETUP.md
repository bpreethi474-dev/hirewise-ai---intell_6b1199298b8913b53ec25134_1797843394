# Milestone 1 — Development Environment Setup & Verification (Subtask 1.2.2)

**Owner:** M4 (`chitrabodimalla2006`)  
**WBS Task:** `1.2.2`  
**Local Project Path:** `C:\Users\Asus\.gemini\antigravity\scratch\hirewise-ai`

---

## 1. Verified Tool Status on This Machine (2026-12-22)

| Tool | Status | Verified Path / Version |
| :--- | :--- | :--- |
| Python | Installed | `Python 3.13.15` (`C:\Users\Asus\AppData\Local\Programs\Python\Python313\python.exe`) |
| Node.js | Installed | `v24.19.0` (`C:\Program Files\nodejs\node.exe`) |
| npm | Installed | `11.17.0` (`C:\Program Files\nodejs\npm.ps1`) |
| Git | **Installed** | `git version 2.56.1.windows.2` (`C:\Program Files\Git\cmd\git.exe`) |
| Python `.venv` & packages | **Verified (exit 0)** | `fastapi 0.168.4`, `uvicorn 0.58.0`, `pydantic 2.14.4`, `python-dotenv 1.2.4`, `pypdf 7.4.2`, `python-docx 1.2.0`, `langchain 1.7.1`, `langgraph 1.3.5`, `langchain-google-genai 4.6.1` |
| Google Gemini API Key | **Configured locally** | `.env` exists and `GEMINI_API_KEY` is non-placeholder (`AI_MODE=mock` currently) |

> **Security Note:** Never commit `.env` or paste your real `GEMINI_API_KEY` into source code, screenshots, docs, or chat logs.

---

## 2. Project Directory Structure

Existing starter directories from GitHub are preserved without deletion:

```text
hirewise-ai/
├── .env.example                                              # Safe env variable template (M4)
├── .gitignore                                                # Protects .env, .venv, node_modules, data
├── README.md                                                 # Original starter README (preserved)
├── requirements.txt                                          # Shared Python dependency manifest
├── verify_env.py                                             # Local Python package & env checker
├── MASTER_PROJECT_GUIDE.md                                   # Project governance & stack
├── TEAM_MEMBER_REGISTRY.md                                   # M1–M5 identity & task mapping
├── TEAM_ALLOCATION.md                                        # Ownership boundaries
├── WORK_BREAKDOWN_STRUCTURE.md                               # WBS milestones & subtasks
├── DEVELOPMENT_WORKFLOW.md                                   # Contract-first workflow & deps
├── TEAM_PROGRESS.md                                          # Evidence-backed progress register
├── API_CONTRACTS.md                                          # Proposed REST API contract
├── DATABASE_SCHEMA.md                                        # Proposed logical DB entities
├── AI_AGENT_ARCHITECTURE.md                                  # AI agent workflow & safeguards
├── Requirement Analysis and System Architecture/             # M4 Deliverable (Milestone 1)
│   ├── SCOPE_AND_REQUIREMENTS.md                             # Tasks 1.1, 1.1.1, 1.1.2
│   ├── SYSTEM_ARCHITECTURE.md                                # Tasks 1.2, 1.2.1
│   └── ENVIRONMENT_SETUP.md                                  # Task 1.2.2 (this file)
├── Resume Upload and Intelligent Information Extraction Module/ # M5 Deliverable (Milestone 2)
├── AI-Powered Candidate Analysis and Screening Engine/       # M2 Deliverable (Milestone 3)
├── Recruitment Management Web Application and Dashboard/     # M3 Deliverable (Milestone 4)
└── AI Agent Integration, Testing and Deployment/             # M1 Deliverable (Milestone 5)
```

---

## 3. Backend Python Environment Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python verify_env.py
```

## 4. Frontend Setup Reference (for M3 — Task 4.2.1)
Node.js `v24.19.0` and npm `11.17.0` are already installed. When M3 initializes the React + TypeScript + Vite + Tailwind app inside `Recruitment Management Web Application and Dashboard/`:
```powershell
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install -D tailwindcss @tailwindcss/vite
```

## 5. Google Gemini API Credentials Setup (Local Only)
```powershell
Copy-Item .env.example .env
# Edit .env locally and replace `your_gemini_api_key_here` with your real key
# Set AI_MODE=live once your key is verified; keep AI_MODE=mock otherwise
```

## 6. Git & GitHub Collaboration Setup (Pending Git Installation)
1. Install Git for Windows: `winget install --id Git.Git -e` (or download from git-scm.com), then restart your terminal.
2. Configure your identity:
   ```powershell
   git config --global user.name "chitrabodimalla2006"
   git config --global user.email "your-github-email@example.com"
   ```
3. Connect to the shared repository and push on your M4 branch:
   ```powershell
   git init
   git remote add origin https://github.com/bpreethi474-dev/hirewise-ai---intell_6b1199298b8913b53ec25134_1797843394.git
   git fetch origin main
   git checkout -b feature/m4-requirements-architecture origin/main
   git status
   git add .env.example .gitignore requirements.txt verify_env.py *.md "Requirement Analysis and System Architecture/"
   git commit -m "Implement Milestone 1 (1.1-1.2): requirements, architecture, and env setup"
   git push -u origin feature/m4-requirements-architecture
   ```
4. Open a Pull Request targeting `main` for review. Never push directly to `main` or commit `.env`.
