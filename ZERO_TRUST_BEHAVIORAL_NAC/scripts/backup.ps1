param(
    [string]$Path = 'backup.sql',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Path) { throw "Refusing to overwrite existing backup: $Path" }
if ($DryRun) { Write-Host "Would execute pg_dump from the postgres compose service and write $Path."; exit 0 }

docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > $Path
if ($LASTEXITCODE -ne 0) { throw 'pg_dump failed; do not use the generated file.' }
Write-Host "Created $Path. Store it encrypted outside this repository."

