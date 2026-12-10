# Start the FastAPI server with auto-reload on 127.0.0.1:8000.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $root "backend")

if (-not (Test-Path ".venv/Scripts/python.exe")) {
    throw "Virtual environment missing. Run scripts/setup.ps1 first."
}

& ".venv/Scripts/python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
