$ErrorActionPreference = 'Stop'
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python 3.12+ is required.' }
if (-not (Test-Path .env)) { Copy-Item .env.example .env; Write-Host 'Created .env; replace all placeholders before Docker use.' }
if (-not (Test-Path .venv)) { python -m venv .venv }
& .\.venv\Scripts\python -m pip install --upgrade pip
& .\.venv\Scripts\python -m pip install -r services/api/requirements.txt
Write-Host 'Bootstrap complete. Docker Desktop is required for compose services.'

