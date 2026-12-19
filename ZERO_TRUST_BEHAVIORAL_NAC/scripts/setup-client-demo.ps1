$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$runtimeEnv = Join-Path $root 'sandbox\runtime\.env'

try {
    & docker version --format '{{.Server.Version}}' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is not running.' }
}
catch {
    throw 'Start Docker Desktop, wait until its engine is running, then run this script again.'
}

if (Test-Path -LiteralPath $runtimeEnv) {
    throw 'A client-demo runtime already exists. Do not recreate it; use the existing sandbox or request an approved reset procedure.'
}

& (Join-Path $PSScriptRoot 'initialize-sandbox-environment.ps1')
& (Join-Path $PSScriptRoot 'start-sandbox-environment.ps1')
& (Join-Path $PSScriptRoot 'provision-sandbox-accounts.ps1')

if ($LASTEXITCODE -ne 0) { throw 'Client-demo account provisioning did not complete.' }

Write-Host ''
Write-Host 'Client demo setup is complete.'
Write-Host 'Open http://127.0.0.1:8089/ in Edge and select Sign in securely.'
Write-Host 'Initial one-time demo credentials are stored locally in sandbox/runtime/initial-credentials.txt.'
Write-Host 'Do not share or upload that credentials file.'
