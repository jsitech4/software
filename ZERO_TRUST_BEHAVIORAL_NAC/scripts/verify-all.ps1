$ErrorActionPreference = 'Stop'
if (-not (Test-Path .venv)) { & "$PSScriptRoot\bootstrap-dev.ps1" }
$py = Join-Path (Resolve-Path .venv) 'Scripts\python.exe'
& $py -m ruff check services/api/app tests
& $py -m pytest tests/unit tests/integration tests/security -q --junitxml=artifacts/test-reports/pytest.xml
npm --prefix apps/participant-web install
npm --prefix apps/participant-web run build
npm --prefix apps/admin-web install
npm --prefix apps/admin-web run build
docker compose config | Out-Null
Write-Host 'Verification passed.'

