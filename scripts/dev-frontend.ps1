# Start the Vite development server on 127.0.0.1:5173.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $root "frontend")

if (-not (Test-Path "node_modules")) {
    throw "Frontend dependencies missing. Run scripts/setup.ps1 first."
}

npm run dev
