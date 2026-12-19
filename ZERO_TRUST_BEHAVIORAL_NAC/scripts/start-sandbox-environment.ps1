$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $root 'sandbox\runtime\.env'
$overlay = Join-Path $root 'infra\sandbox\compose.sandbox.yaml'
if (-not (Test-Path -LiteralPath $envFile)) { throw 'Initialize the sandbox before starting it.' }
if (-not (Test-Path -LiteralPath $overlay)) { throw 'Sandbox Compose overlay is missing.' }
$cfg = @{}
Get-Content -LiteralPath $envFile | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { $cfg[$matches[1]] = $matches[2] } }
function Invoke-Sandbox([string[]]$composeArgs) {
  & docker compose --project-name ztbnac-sandbox --env-file $envFile -f (Join-Path $root 'compose.yaml') -f $overlay @composeArgs
  if ($LASTEXITCODE -ne 0) { throw 'Sandbox command failed.' }
}

Invoke-Sandbox @('up', '-d', '--build')
$deadline = (Get-Date).AddMinutes(3)
$apiReady = $false
$identityReady = $false
do {
  try {
    $response = Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8089/api/v1/health/live' -TimeoutSec 5
    $apiReady = $response.StatusCode -eq 200
  } catch { $apiReady = $false }
  try {
    $identityResponse = Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8089/idp/realms/zero-trust-nac/.well-known/openid-configuration' -TimeoutSec 5
    $identityReady = $identityResponse.StatusCode -eq 200
  } catch { $identityReady = $false }
  if ($apiReady -and $identityReady) { break }
  Start-Sleep -Seconds 3
} while ((Get-Date) -lt $deadline)
if (-not $apiReady -or -not $identityReady) { throw 'Sandbox API or identity service did not become ready on 127.0.0.1:8089.' }

$setup = @'
/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080/idp --realm master --user "$KCADM_USERNAME" --password "$KCADM_PASSWORD" >/dev/null
/opt/keycloak/bin/kcadm.sh get clients -r zero-trust-nac -q clientId=participant-bff | grep -m1 '"id"' | cut -d '"' -f4 | while read CLIENT; do
  test -n "$CLIENT"
  /opt/keycloak/bin/kcadm.sh update clients/$CLIENT -r zero-trust-nac -s 'redirectUris=["http://127.0.0.1:8089/api/v1/auth/callback"]' -s 'webOrigins=["http://127.0.0.1:8089"]' >/dev/null
done
'@
$encodedSetup = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($setup))
$decodeAndRun = "echo $encodedSetup | base64 -d | sh"
Invoke-Sandbox @('exec', '-T', '-e', "KCADM_USERNAME=$($cfg.KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME)", '-e', "KCADM_PASSWORD=$($cfg.KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD)", 'keycloak', 'sh', '-c', $decodeAndRun) | Out-Null
Write-Host 'Sandbox is ready at http://127.0.0.1:8089/ (PFG Cravings on port 80 was not changed).'
