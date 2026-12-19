param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$')]
    [string]$PublicHostname,
    [string]$Realm = 'zero-trust-nac',
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
if ($PublicHostname -match '(^|\.)localhost$' -or [System.Net.IPAddress]::TryParse($PublicHostname, [ref]$null)) {
    throw 'A production Keycloak configuration requires a public DNS hostname.'
}

$origin = "https://$PublicHostname"
$redirectUri = "$origin/api/v1/auth/callback"
if (-not $Apply) {
    Write-Host "Would update Keycloak realm '$Realm' client 'participant-bff' with redirect URI $redirectUri and web origin $origin. Re-run with -Apply only against the intended production stack."
    exit 0
}

if (-not (Test-Path .env)) { throw 'A production .env is required before applying Keycloak changes.' }
$envText = Get-Content -Raw -LiteralPath .env
function Get-DotEnvValue([string]$Name) {
    $match = [regex]::Match($envText, "(?m)^$([regex]::Escape($Name))=(.+)$")
    if (-not $match.Success) { throw "Missing $Name in .env." }
    return $match.Groups[1].Value.Trim()
}

$adminUser = Get-DotEnvValue 'KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME'
$adminPassword = Get-DotEnvValue 'KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD'
if ($adminPassword -match 'change-before-use|replace-with|change-me') {
    throw 'Refusing to use a placeholder Keycloak bootstrap password.'
}

$composeFiles = @('-f', 'compose.yaml', '-f', 'compose.production.yaml')
$previousPublicHostname = $env:PUBLIC_HOSTNAME
try {
    $env:PUBLIC_HOSTNAME = $PublicHostname
    & docker compose @composeFiles exec -T -e "KCADM_USERNAME=$adminUser" -e "KCADM_PASSWORD=$adminPassword" keycloak sh -c '/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080/idp --realm master --user "$KCADM_USERNAME" --password "$KCADM_PASSWORD" >/dev/null'
    if ($LASTEXITCODE -ne 0) { throw 'Could not authenticate to the production Keycloak administration API.' }

    $clients = (& docker compose @composeFiles exec -T keycloak /opt/keycloak/bin/kcadm.sh get clients -r $Realm -q clientId=participant-bff | ConvertFrom-Json)
    $client = $clients | Select-Object -First 1
    if (-not $client) { throw "Keycloak client 'participant-bff' was not found in realm '$Realm'." }

    $clientUpdate = @{ redirectUris = @($redirectUri); webOrigins = @($origin) } | ConvertTo-Json -Compress
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($clientUpdate))
    $temporaryFile = '/tmp/participant-bff-production-origins.json'
    & docker compose @composeFiles exec -T keycloak sh -c "echo $encoded | base64 -d > $temporaryFile"
    & docker compose @composeFiles exec -T keycloak /opt/keycloak/bin/kcadm.sh update "clients/$($client.id)" -r $Realm -f $temporaryFile
    if ($LASTEXITCODE -ne 0) { throw 'Could not update the participant BFF production redirect URI and web origin.' }

    $updated = (& docker compose @composeFiles exec -T keycloak /opt/keycloak/bin/kcadm.sh get "clients/$($client.id)" -r $Realm | ConvertFrom-Json)
    if ($updated.redirectUris -notcontains $redirectUri -or $updated.webOrigins -notcontains $origin) {
        throw 'Keycloak did not retain the requested production redirect URI and web origin.'
    }
    Write-Host "Configured production Keycloak redirect URI and web origin for realm '$Realm'."
}
finally {
    if ($null -eq $previousPublicHostname) { Remove-Item Env:PUBLIC_HOSTNAME -ErrorAction SilentlyContinue }
    else { $env:PUBLIC_HOSTNAME = $previousPublicHostname }
}
