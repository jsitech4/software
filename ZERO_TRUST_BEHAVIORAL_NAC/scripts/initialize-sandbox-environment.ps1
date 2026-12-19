param([switch]$ResetFailedSandbox)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $root 'sandbox\runtime'
$envFile = Join-Path $runtime '.env'
if (Test-Path -LiteralPath $envFile) {
  if (-not $ResetFailedSandbox) { throw 'Sandbox runtime already exists; it was not overwritten.' }
  Remove-Item -LiteralPath $envFile -Force
}
New-Item -ItemType Directory -Force -Path $runtime | Out-Null
function New-Secret { $bytes = New-Object byte[] 32; $rng = [Security.Cryptography.RandomNumberGenerator]::Create(); try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }; [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+','-').Replace('/','_') }
$dbPassword = New-Secret
$internalToken = New-Secret
$sessionSecret = New-Secret
$bootstrapPassword = New-Secret
@(
  "POSTGRES_PASSWORD=$dbPassword",
  "DATABASE_URL=postgresql+psycopg://ztbnac:$dbPassword@postgres:5432/ztbnac",
  "INTERNAL_AUTHZ_TOKEN=$internalToken",
  "SESSION_SIGNING_SECRET=$sessionSecret",
  'KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME=sandbox-admin',
  "KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD=$bootstrapPassword",
  'KEYCLOAK_PUBLIC_HOSTNAME=http://localhost/idp',
  'KEYCLOAK_PUBLIC_URL=http://localhost/idp',
  'PUBLIC_ORIGIN=http://localhost',
  'LOCAL_DEMO_MODE=true'
) | Set-Content -LiteralPath $envFile -Encoding utf8
Write-Host 'Created ignored sandbox runtime configuration. Do not share its secret values.'
