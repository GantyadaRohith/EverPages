# EverPages — one-time local setup (Windows PowerShell).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "==> Creating Python virtual environment" -ForegroundColor Cyan
if (-not (Test-Path "backend/.venv")) {
    python -m venv backend/.venv
}

Write-Host "==> Installing backend dependencies" -ForegroundColor Cyan
& "backend/.venv/Scripts/python.exe" -m pip install --upgrade pip
& "backend/.venv/Scripts/python.exe" -m pip install -r backend/requirements.txt

Write-Host "==> Installing frontend dependencies" -ForegroundColor Cyan
Push-Location frontend
npm install
Pop-Location

Write-Host "==> Creating environment files" -ForegroundColor Cyan
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
if (-not (Test-Path "frontend/.env.local")) { Copy-Item "frontend/.env.example" "frontend/.env.local" }

Write-Host ""
Write-Host "Setup complete. Edit .env and set MONGODB_URI." -ForegroundColor Green
Write-Host "Then run: scripts/dev-backend.ps1  and  scripts/dev-frontend.ps1"
