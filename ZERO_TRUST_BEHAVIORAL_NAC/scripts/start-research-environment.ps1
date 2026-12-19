$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $projectRoot 'research\runtime\.env'
if (-not (Test-Path $envFile)) {
    throw 'Research environment is not initialized. Run scripts/initialize-research-environment.ps1 first.'
}

docker compose --project-name ztbnac-research --env-file $envFile -f compose.yaml -f infra/research/compose.research.yaml up -d
if ($LASTEXITCODE -ne 0) { throw 'Could not start the research environment.' }
docker compose --project-name ztbnac-research --env-file $envFile -f compose.yaml -f infra/research/compose.research.yaml ps
