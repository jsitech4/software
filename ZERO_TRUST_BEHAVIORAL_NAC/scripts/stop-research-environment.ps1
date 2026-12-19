$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $projectRoot 'research\runtime\.env'
if (-not (Test-Path $envFile)) {
    throw 'Research environment is not initialized; no action was taken.'
}

# Stops containers only. It deliberately retains database, Keycloak, Redis, and
# model-artifact volumes so an approved study is not accidentally deleted.
docker compose --project-name ztbnac-research --env-file $envFile -f compose.yaml -f infra/research/compose.research.yaml stop
if ($LASTEXITCODE -ne 0) { throw 'Could not stop the research environment.' }
