param([switch]$DryRun)
if($DryRun){Write-Host 'Would execute pg_dump from the postgres compose service.';exit 0}
docker compose exec -T postgres pg_dump -U $env:POSTGRES_USER $env:POSTGRES_DB > backup.sql
Write-Host 'Created backup.sql. Store it encrypted outside this repository.'

