$ErrorActionPreference = 'Stop'
if (-not (Test-Path .env)) { throw 'Copy .env.example to .env and replace placeholders first.' }
docker compose up -d --build
& "$PSScriptRoot\configure-keycloak-amr.ps1"
docker compose ps

