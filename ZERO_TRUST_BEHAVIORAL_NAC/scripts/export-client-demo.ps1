[CmdletBinding()]
param(
    [string]$Version = 'v0.1',
    [string]$DestinationDirectory
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $DestinationDirectory) { $DestinationDirectory = Join-Path $root 'deliverables' }
$destination = [IO.Path]::GetFullPath($DestinationDirectory)
$packageName = "ztbnac-client-demo-$Version"
$archive = Join-Path $destination "$packageName.zip"

if (Test-Path -LiteralPath $archive) {
    throw "Refusing to overwrite an existing client-demo archive: $archive"
}

$includedPaths = @(
    'apps',
    'services\api',
    'infra\caddy',
    'infra\envoy',
    'infra\keycloak',
    'infra\opa',
    'infra\sandbox',
    'compose.yaml',
    'alembic.ini',
    '.gitignore',
    '.env.example',
    'CLIENT_START_HERE.md',
    'INITIAL_CREDENTIALS_READ_ME.txt',
    'README.md',
    'docs\architecture.md',
    'docs\client-demo-handover.md',
    'docs\client-scope-and-limitations.md',
    'docs\known-limitations.md',
    'docs\ml-methodology.md',
    'docs\privacy-and-ethics.md',
    'scripts\initialize-sandbox-environment.ps1',
    'scripts\provision-sandbox-accounts.ps1',
    'scripts\record-sandbox-session-label.ps1',
    'scripts\setup-client-demo.ps1',
    'scripts\start-sandbox-environment.ps1',
    'scripts\test-e2e.ps1',
    'scripts\performance-smoke.ps1'
)

$temporaryRoot = Join-Path ([IO.Path]::GetTempPath()) ("ztbnac-client-demo-" + [guid]::NewGuid().ToString('N'))
$packageRoot = Join-Path $temporaryRoot $packageName
New-Item -ItemType Directory -Force -Path $packageRoot | Out-Null

function Copy-ClientDemoSource([string]$source, [string]$target) {
    if ((Get-Item -LiteralPath $source).PSIsContainer) {
        New-Item -ItemType Directory -Force -Path $target | Out-Null
        & robocopy $source $target /E /XD node_modules dist __pycache__ .pytest_cache .ruff_cache /XF .env initial-credentials.txt supervised-session-labels.jsonl *.pyc /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -gt 7) {
            throw "Source copy failed for $source (robocopy exit code $LASTEXITCODE)."
        }
        return
    }
    Copy-Item -LiteralPath $source -Destination $target -Force
}

try {
    foreach ($relativePath in $includedPaths) {
        $source = Join-Path $root $relativePath
        if (-not (Test-Path -LiteralPath $source)) {
            throw "Required client-demo source is missing: $relativePath"
        }
        $target = Join-Path $packageRoot $relativePath
        $targetParent = Split-Path -Parent $target
        New-Item -ItemType Directory -Force -Path $targetParent | Out-Null
        Copy-ClientDemoSource $source $target
    }

    $prohibited = @('.env', 'initial-credentials.txt', 'supervised-session-labels.jsonl')
    $found = @(Get-ChildItem -LiteralPath $packageRoot -Force -Recurse -File | Where-Object { $prohibited -contains $_.Name })
    if ($found.Count -gt 0) {
        throw 'Client-demo staging area contains a prohibited runtime or credential file.'
    }

    New-Item -ItemType Directory -Force -Path $destination | Out-Null
    Compress-Archive -LiteralPath $packageRoot -DestinationPath $archive -CompressionLevel Optimal
    Write-Host "Created clean client-demo archive: $archive"
    Write-Host "SHA256: $((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash)"
    Write-Host 'The archive contains no runtime database, .env file, credentials, labels, research records, or model artefacts.'
}
finally {
    if (Test-Path -LiteralPath $temporaryRoot) {
        Remove-Item -LiteralPath $temporaryRoot -Recurse -Force
    }
}
