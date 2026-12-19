$ErrorActionPreference = 'Stop'

function Invoke-NativeChecked {
  param(
    [Parameter(Mandatory = $true)]
    [string] $Command,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Arguments
  )

  & $Command @Arguments
  if ($LASTEXITCODE -ne 0) {
    throw "Native command failed with exit code ${LASTEXITCODE}: $Command $($Arguments -join ' ')"
  }
}

if (-not (Test-Path .venv)) {
  & "$PSScriptRoot\bootstrap-dev.ps1"
  if ($LASTEXITCODE -ne 0) {
    throw "Bootstrap failed with exit code ${LASTEXITCODE}."
  }
}
$py = Join-Path (Resolve-Path .venv) 'Scripts\python.exe'
Invoke-NativeChecked $py -m ruff check services/api/app tests
Invoke-NativeChecked $py -m pytest tests/unit tests/integration tests/security -q --junitxml=artifacts/test-reports/pytest.xml
Invoke-NativeChecked $py -m pip_audit -r services/api/requirements.txt
Invoke-NativeChecked npm --prefix apps/participant-web install
Invoke-NativeChecked npm --prefix apps/participant-web run build
Invoke-NativeChecked npm --prefix apps/admin-web install
Invoke-NativeChecked npm --prefix apps/admin-web run build
# Keep rendered secret values out of terminal transcripts and CI logs.
Invoke-NativeChecked docker compose config --no-interpolate | Out-Null
$previousPublicHostname = $env:PUBLIC_HOSTNAME
try {
  if (-not $env:PUBLIC_HOSTNAME) { $env:PUBLIC_HOSTNAME = 'verify.invalid' }
  Invoke-NativeChecked docker compose -f compose.yaml -f compose.production.yaml config --no-interpolate | Out-Null
  $productionCaddy = (Resolve-Path 'infra/caddy/Caddy.productionfile').Path
  Invoke-NativeChecked docker run --rm --env "PUBLIC_HOSTNAME=$env:PUBLIC_HOSTNAME" --volume "${productionCaddy}:/etc/caddy/Caddyfile:ro" caddy:2.9-alpine caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile | Out-Null
}
finally {
  if ($null -eq $previousPublicHostname) { Remove-Item Env:PUBLIC_HOSTNAME -ErrorAction SilentlyContinue }
  else { $env:PUBLIC_HOSTNAME = $previousPublicHostname }
}
Write-Host 'Verification passed.'

