$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    throw ".venv is missing. Run .\\scripts\\setup.ps1 first."
}

& .\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
