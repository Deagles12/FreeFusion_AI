$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    throw ".venv is missing. Run .\\scripts\\setup.ps1 first."
}

& .\.venv\Scripts\python -m app.telegram_bot
