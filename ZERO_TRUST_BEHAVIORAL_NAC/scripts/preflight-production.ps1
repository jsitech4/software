param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$')]
    [string]$PublicHostname
)

$ErrorActionPreference = 'Stop'

if ($PublicHostname -match '(^|\.)localhost$' -or [System.Net.IPAddress]::TryParse($PublicHostname, [ref]$null)) {
    throw 'A production preflight requires a public DNS hostname, not localhost or an IP address.'
}
if (-not (Test-Path .env)) { throw 'Copy .env.example to .env and set production secrets before preflight.' }

$sensitiveNames = @('POSTGRES_PASSWORD', 'INTERNAL_AUTHZ_TOKEN', 'SESSION_SIGNING_SECRET', 'KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD')
$entries = @{}
Get-Content -LiteralPath .env | ForEach-Object {
    if ($_ -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { $entries[$matches[1]] = $matches[2] }
}
foreach ($name in $sensitiveNames) {
    $value = [string]$entries[$name]
    if ([string]::IsNullOrWhiteSpace($value) -or $value -match 'change-me|change-before-use|replace-with') {
        throw "Production preflight found an unset or placeholder value for $name."
    }
}

$previousPublicHostname = $env:PUBLIC_HOSTNAME
try {
    $env:PUBLIC_HOSTNAME = $PublicHostname
    docker compose -f compose.yaml -f compose.production.yaml config --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Production Compose configuration is invalid.' }

    $productionCaddy = (Resolve-Path 'infra/caddy/Caddy.productionfile').Path
    docker run --rm --env "PUBLIC_HOSTNAME=$PublicHostname" --volume "${productionCaddy}:/etc/caddy/Caddyfile:ro" caddy:2.9-alpine caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
    if ($LASTEXITCODE -ne 0) { throw 'Production Caddyfile is invalid.' }
}
finally {
    if ($null -eq $previousPublicHostname) { Remove-Item Env:PUBLIC_HOSTNAME -ErrorAction SilentlyContinue }
    else { $env:PUBLIC_HOSTNAME = $previousPublicHostname }
}

Write-Host "Production configuration preflight passed for $PublicHostname. DNS, firewall, TLS issuance, Keycloak realm migration, and deployment remain separate actions."
