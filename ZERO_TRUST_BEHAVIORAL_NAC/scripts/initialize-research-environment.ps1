param(
    # The realm import has fixed loopback redirect URIs for this controlled
    # local deployment. A different port requires a separately reviewed realm.
    [ValidateSet(8088)]
    [int]$Port = 8088,
    # For an attended Codex setup, generate a strong local-only bootstrap
    # credential rather than transmitting a password through chat or a shell.
    [switch]$GenerateBootstrapAdminPassword,
    # Resume a failed first initialization without replacing the private
    # runtime file or its credentials.
    [switch]$Resume
)

$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$runtimeDirectory = Join-Path $projectRoot 'research\runtime'
$envFile = Join-Path $runtimeDirectory '.env'
$projectName = 'ztbnac-research'
$realm = 'zero-trust-nac-research'
$overlay = 'infra/research/compose.research.yaml'

 $runtimeExists = Test-Path $envFile
if ($runtimeExists -and -not $Resume) {
    throw "Research environment runtime already exists at $envFile. Use scripts/start-research-environment.ps1, or use -Resume only after a documented failed first initialization; do not overwrite existing research secrets or data."
}

function New-LocalSecret {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
        return [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    }
    finally {
        $rng.Dispose()
    }
}

function Convert-SecureStringToPlainText([Security.SecureString]$Value) {
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

function Invoke-ResearchCompose {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    & docker compose --project-name $projectName --env-file $envFile -f compose.yaml -f $overlay @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Docker Compose failed: $($Arguments -join ' ')"
    }
}

if ($runtimeExists) {
    Write-Host 'Resuming failed research initialization with the existing private runtime file.'
}
else {
    New-Item -ItemType Directory -Force $runtimeDirectory | Out-Null
    if ($GenerateBootstrapAdminPassword) {
        $adminPassword = New-LocalSecret
        Write-Host 'Generated a private Keycloak bootstrap-administrator password and stored it only in research/runtime/.env.'
    }
    else {
        Write-Host 'Choose a private local Keycloak administrator password. It will be stored only in research/runtime/.env and will not be printed.'
        $secureAdminPassword = Read-Host 'Research Keycloak administrator password' -AsSecureString
        $adminPassword = Convert-SecureStringToPlainText $secureAdminPassword
    }
    if ([string]::IsNullOrWhiteSpace($adminPassword) -or $adminPassword.Length -lt 16) {
        throw 'Choose a non-empty administrator password of at least 16 characters.'
    }

    $databasePassword = New-LocalSecret
    $sessionSecret = New-LocalSecret
    $internalAuthzToken = New-LocalSecret
    $envLines = @(
        'POSTGRES_DB=ztbnac_research',
        'POSTGRES_USER=ztbnac_research',
        "POSTGRES_PASSWORD=$databasePassword",
        "DATABASE_URL=postgresql+psycopg://ztbnac_research:$databasePassword@postgres:5432/ztbnac_research",
        'REDIS_URL=redis://redis:6379/0',
        'BEHAVIOR_WINDOW_RATE_LIMIT=6',
        'BEHAVIOR_WINDOW_RATE_WINDOW_SECONDS=60',
        "SESSION_SIGNING_SECRET=$sessionSecret",
        "INTERNAL_AUTHZ_TOKEN=$internalAuthzToken",
        "KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME=research-local-admin",
        "KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD=$adminPassword",
        'PUBLIC_ORIGIN=http://127.0.0.1:8088',
        'KEYCLOAK_PUBLIC_URL=http://127.0.0.1:8088/idp',
        'KEYCLOAK_PUBLIC_HOSTNAME=http://127.0.0.1:8088/idp',
        'KEYCLOAK_REALM=zero-trust-nac-research',
        'KEYCLOAK_CLIENT_ID=participant-bff',
        'OIDC_ATTEMPT_MINUTES=30',
        "RESEARCH_PORT=$Port",
        'LOCAL_DEMO_MODE=false'
    )
    [IO.File]::WriteAllLines($envFile, $envLines, [Text.UTF8Encoding]::new($false))
}

try {
    Invoke-ResearchCompose config --no-interpolate | Out-Null
    Invoke-ResearchCompose up -d --build
    & "$PSScriptRoot\configure-keycloak-amr.ps1" -Realm $realm -EnvFile $envFile -ProjectName $projectName -ComposeFiles @($overlay)
    if ($LASTEXITCODE -ne 0) {
        throw 'Keycloak AMR configuration failed.'
    }
    Invoke-ResearchCompose ps
    Write-Host "Research environment initialized at http://127.0.0.1:$Port/. Record this setup in docs/local-research-environment.md before collecting data."
}
catch {
    Write-Warning 'Initialization did not complete. The generated secret file was retained so that partially created state is not silently replaced. Review Docker status and the runbook before retrying.'
    throw
}
finally {
    $adminPassword = $null
    $databasePassword = $null
    $sessionSecret = $null
    $internalAuthzToken = $null
}
