param([Parameter(Mandatory=$true)][string]$Path,[switch]$DryRun)
if(-not(Test-Path -LiteralPath $Path)){throw 'Backup file does not exist.'}
if($DryRun){Write-Host "Would validate and restore $Path";exit 0}
Get-Content -Raw -LiteralPath $Path | docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U $env:POSTGRES_USER $env:POSTGRES_DB

