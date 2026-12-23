# HireWise AI — Deployment Guide (M1 — Subtask 5.3.1)

## Option A: Local Windows Launch (Recommended for Demo)
```powershell
powershell -ExecutionPolicy Bypass -File "AI Agent Integration, Testing and Deployment\deployment\start_local.ps1"
```
This launches:
- **FastAPI Backend:** `http://localhost:8000` (Swagger docs at `/docs`, health at `/health`)
- **React Frontend:** `http://localhost:5173`

## Option B: Docker Compose (Backend + Frontend + Persistent SQLite Volume)
1. Ensure repo-root `.env` exists (copy from `.env.example`; never commit `.env`).
2. Build and start containers:
   ```powershell
   docker compose -f "AI Agent Integration, Testing and Deployment/deployment/docker-compose.yml" up --build
   ```
3. Access:
   - **Backend API:** `http://localhost:8000/health` and `http://localhost:8000/docs`
   - **Frontend UI:** `http://localhost:3000`

## Environment Variables Checklist
- Keep `GEMINI_API_KEY` only in backend `.env` or your cloud secret manager.
- Set `AI_MODE=live` only after verifying your Gemini API key; otherwise leave `AI_MODE=mock`.
- Set `CORS_ORIGINS` to your deployed frontend origin(s) in production.
- Set `VITE_API_BASE_URL` at frontend build time to your deployed backend URL.

## Cloud Deployment Status
Live cloud hosting provider and deployed URL are **not yet confirmed** by the team. Container definitions (`Dockerfile.backend`, `Dockerfile.frontend`, `nginx.conf`, `docker-compose.yml`) are ready for deployment once a host (e.g., Render, Railway, Cloud Run, or Azure App Service) is selected.
