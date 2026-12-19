param(
    [Parameter(Mandatory = $true)][string]$Path,
    [ValidatePattern('^[A-Za-z_][A-Za-z0-9_]{0,62}$')][string]$TargetDatabase = 'ztbnac_restore_drill',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Path)) { throw 'Backup file does not exist.' }
$primaryDatabase = [string](docker compose exec -T postgres sh -c 'printf %s "$POSTGRES_DB"')
if ($TargetDatabase -eq $primaryDatabase) {
    throw 'Refusing to restore into the live primary database. Restore to an isolated database and promote it only through an approved recovery procedure.'
}
if ($DryRun) { Write-Host "Would recreate isolated database $TargetDatabase and restore $Path into it."; exit 0 }

# The explicit target prevents a routine drill from overwriting the running
# application database. It is limited to a validated PostgreSQL identifier.
docker compose exec -T postgres sh -c 'dropdb -U "$POSTGRES_USER" --if-exists "$1" && createdb -U "$POSTGRES_USER" "$1"' sh $TargetDatabase
if ($LASTEXITCODE -ne 0) { throw "Could not prepare isolated restore database $TargetDatabase." }
Get-Content -Raw -LiteralPath $Path | docker compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"' sh $TargetDatabase
if ($LASTEXITCODE -ne 0) { throw "Restore into $TargetDatabase failed; preserve the backup for investigation." }
$verificationQuery = 'SELECT version_num FROM alembic_version; SELECT count(*) FROM users; SELECT count(*) FROM audit_events;'
$summary = [string]($verificationQuery | docker compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1" -At' sh $TargetDatabase)
if ($LASTEXITCODE -ne 0) { throw "Post-restore verification for $TargetDatabase failed." }
Write-Host "Restore verified in isolated database ${TargetDatabase}: $summary"

