param(
    # Explicitly repair only a newly created, undistributed account set. The
    # script refuses this mode if the local credential register has any entries.
    [switch]$ResetUndistributedCredentials
)

$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $projectRoot 'research\runtime\.env'
$projectName = 'ztbnac-research'
$overlay = 'infra/research/compose.research.yaml'
$realm = 'zero-trust-nac-research'
$credentialFile = Join-Path $projectRoot 'research\runtime\initial-credentials.txt'

if (-not (Test-Path $envFile)) {
    throw 'Research environment is not initialized. Run scripts/initialize-research-environment.ps1 first.'
}
if ($ResetUndistributedCredentials -and (Test-Path $credentialFile)) {
    $existingCredentialEntries = Get-Content -LiteralPath $credentialFile | Where-Object {
        -not [string]::IsNullOrWhiteSpace($_) -and -not $_.StartsWith('#')
    }
    if ($existingCredentialEntries) {
        throw 'Refusing to reset credentials because the local register contains issued entries. Resolve this through the approved account-recovery process.'
    }
}

$envText = Get-Content -Raw -LiteralPath $envFile
function Get-DotEnvValue([string]$Name) {
    $match = [regex]::Match($envText, "(?m)^$([regex]::Escape($Name))=(.+)$")
    if (-not $match.Success -or [string]::IsNullOrWhiteSpace($match.Groups[1].Value)) {
        throw "Missing required local value: $Name"
    }
    return $match.Groups[1].Value.Trim()
}

function Invoke-ResearchCompose {
    param([Parameter(Mandatory = $true)][string[]]$ComposeArguments)
    & docker compose --project-name $projectName --env-file $envFile -f compose.yaml -f $overlay @ComposeArguments
}

function New-TemporaryPassword {
    $bytes = New-Object byte[] 24
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
        return [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    }
    finally {
        $rng.Dispose()
    }
}

function Write-ContainerJson([hashtable]$Value, [string]$Path) {
    $json = $Value | ConvertTo-Json -Compress
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($json))
    Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', 'sh', '-c', "echo $encoded | base64 -d > $Path") | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not create private Keycloak request file $Path." }
}

$bootstrapUser = Get-DotEnvValue 'KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME'
$bootstrapPassword = Get-DotEnvValue 'KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD'
$authenticated = $false
for ($attempt = 1; $attempt -le 30; $attempt++) {
    # kcadm writes a normal login-status message to stderr on success.
    $savedPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    Invoke-ResearchCompose -ComposeArguments @('exec', '-T', '-e', "KCADM_USERNAME=$bootstrapUser", '-e', "KCADM_PASSWORD=$bootstrapPassword", 'keycloak', 'sh', '-c', '/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080/idp --realm master --user "$KCADM_USERNAME" --password "$KCADM_PASSWORD" >/dev/null') 2>$null | Out-Null
    $credentialExitCode = $LASTEXITCODE
    $ErrorActionPreference = $savedPreference
    if ($credentialExitCode -eq 0) { $authenticated = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $authenticated) {
    throw 'Could not authenticate the local Keycloak bootstrap administrator. Confirm the research stack is healthy.'
}

$accounts = @(
    @{ Username = 'P01'; Role = 'participant' },
    @{ Username = 'P02'; Role = 'participant' },
    @{ Username = 'P03'; Role = 'participant' },
    @{ Username = 'P04'; Role = 'participant' },
    @{ Username = 'P05'; Role = 'participant' },
    @{ Username = 'research-admin'; Role = 'admin' }
)

$newCredentials = @()
foreach ($account in $accounts) {
    $matches = Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', 'users', '-r', $realm, '-q', "username=$($account.Username)") | ConvertFrom-Json
    $user = @($matches | Where-Object { $_.username -eq $account.Username }) | Select-Object -First 1
    $isNew = $null -eq $user
    if ($isNew) {
        $userFile = "/tmp/create-$($account.Username).json"
        Write-ContainerJson -Value @{ username = $account.Username; enabled = $true; requiredActions = @('CONFIGURE_TOTP') } -Path $userFile
        Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'create', 'users', '-r', $realm, '-f', $userFile) | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "Could not create account $($account.Username)." }

        $matches = Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', 'users', '-r', $realm, '-q', "username=$($account.Username)") | ConvertFrom-Json
        $user = @($matches | Where-Object { $_.username -eq $account.Username }) | Select-Object -First 1
        if (-not $user) { throw "Could not read newly created account $($account.Username)." }
    }

    # Use the immutable Keycloak ID, not username lookup, so a resumed run can
    # repair a partially created pseudonymous account without creating another.
    Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'add-roles', '-r', $realm, '--uid', $user.id, '--rolename', $account.Role) | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not assign role $($account.Role) to $($account.Username)." }

    if ($isNew -or $ResetUndistributedCredentials) {
        $temporaryPassword = New-TemporaryPassword
        Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'set-password', '-r', $realm, '--userid', $user.id, '--new-password', $temporaryPassword, '--temporary') | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "Could not set a one-time password for $($account.Username)." }

        $newCredentials += "$($account.Username) | $temporaryPassword | one-time password; set a private replacement and configure TOTP at first sign-in"
    }
    else {
        Write-Host "Account $($account.Username) already existed; verified role $($account.Role) without changing its credentials."
    }
}

if ($newCredentials.Count -gt 0) {
    if (-not (Test-Path $credentialFile)) {
        [IO.File]::WriteAllLines($credentialFile, @(
            '# One-time study-account credentials. Do not email, commit, upload, or paste this file into chat.',
            '# Deliver each line only to its intended account holder through the approved secure process.',
            '# Delete the applicable line only after the participant has changed the password and completed TOTP enrollment, subject to the approved retention procedure.',
            ''
        ), [Text.UTF8Encoding]::new($false))
    }
    [IO.File]::AppendAllLines($credentialFile, [string[]]$newCredentials, [Text.UTF8Encoding]::new($false))
    Write-Host "Created $($newCredentials.Count) pseudonymous account(s). One-time credentials were stored only in research/runtime/initial-credentials.txt and were not printed."
}
else {
    Write-Host 'All pseudonymous study accounts already exist; no credential was changed.'
}
