<#
.SYNOPSIS
  Start HireWise AI locally (FastAPI backend + React Vite dev server).
  Reads backend environment variables from repo-root `.env` without exposing secrets.
#>
$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$BackendDir = Join-Path $RepoRoot "Recruitment Management Web Application and Dashboard"
$FrontendDir = Join-Path $BackendDir "frontend"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at $PythonExe. Run: python -m venv .venv && .\.venv\Scripts\pip install -r requirements.txt"
}

if (-not (Test-Path (Join-Path $RepoRoot ".env"))) {
    Write-Warning "Root .env not found. Copying .env.example (AI_MODE=mock). Edit .env locally to enable live Gemini."
    Copy-Item (Join-Path $RepoRoot ".env.example") (Join-Path $RepoRoot ".env")
}

Write-Host "Starting HireWise AI FastAPI backend on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process -FilePath $PythonExe -WorkingDirectory $RepoRoot -ArgumentList @(
    "-m", "uvicorn", "backend.main:app",
    "--app-dir", "`"$BackendDir`"",
    "--reload", "--port", "8000"
)

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
    Push-Location $FrontendDir
    npm install --no-audit --no-fund
    Pop-Location
}

Write-Host "Starting HireWise AI React frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Start-Process -FilePath "npm" -WorkingDirectory $FrontendDir -ArgumentList @("run", "dev")

Write-Host "`nHireWise AI is launching:" -ForegroundColor Green
Write-Host "  Backend API Docs : http://localhost:8000/docs"
Write-Host "  Health Check     : http://localhost:8000/health"
Write-Host "  Frontend UI      : http://localhost:5173"
