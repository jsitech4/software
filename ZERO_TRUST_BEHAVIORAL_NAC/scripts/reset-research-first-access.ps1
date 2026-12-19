param(
    # Use only for an unused account before consent or collection. This makes
    # the selected identities perform password replacement and TOTP enrollment
    # again; it does not delete research records.
    [ValidateSet('research-admin', 'P01', 'P02', 'P03', 'P04', 'P05')]
    [string[]]$Account = @('research-admin', 'P01'),
    [switch]$ConfirmFirstAccessReset
)

$ErrorActionPreference = 'Stop'

if (-not $ConfirmFirstAccessReset) {
    throw 'Refusing to reset first-access credentials without -ConfirmFirstAccessReset.'
}

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$envFile = Join-Path $projectRoot 'research\runtime\.env'
$credentialFile = Join-Path $projectRoot 'research\runtime\initial-credentials.txt'
$projectName = 'ztbnac-research'
$overlay = 'infra/research/compose.research.yaml'
$realm = 'zero-trust-nac-research'
$accounts = @($Account | Select-Object -Unique)

if (-not (Test-Path -LiteralPath $envFile -PathType Leaf)) {
    throw 'Research environment is not initialized. Run scripts/initialize-research-environment.ps1 first.'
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

$newCredentials = [System.Collections.Generic.List[string]]::new()
foreach ($username in $accounts) {
    $matches = Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', 'users', '-r', $realm, '-q', "username=$username") | ConvertFrom-Json
    $user = @($matches | Where-Object { $_.username -ieq $username }) | Select-Object -First 1
    if (-not $user) { throw "Research account $username was not found." }

    # End existing Keycloak SSO sessions before invalidating the credentials.
    Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'create', "users/$($user.id)/logout", '-r', $realm) | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not end Keycloak sessions for $username." }

    $credentialDocuments = @(Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', "users/$($user.id)/credentials", '-r', $realm) | ConvertFrom-Json)
    # PowerShell can preserve Keycloak's JSON array as one nested array.
    # Flatten it before selecting individual credential identifiers.
    $credentials = @()
    foreach ($document in $credentialDocuments) {
        foreach ($credential in $document) { $credentials += $credential }
    }
    $otpCredentialIds = @($credentials | Where-Object { $_.type -eq 'otp' } | ForEach-Object { [string]$_.id })
    foreach ($credentialId in $otpCredentialIds) {
        Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'delete', "users/$($user.id)/credentials/$credentialId", '-r', $realm) | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "Could not remove a registered TOTP credential for $username." }
    }

    $requiredActionsFile = "/tmp/reset-first-access-$username.json"
    Write-ContainerJson -Value @{ requiredActions = @('CONFIGURE_TOTP') } -Path $requiredActionsFile
    Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'update', "users/$($user.id)", '-r', $realm, '-f', $requiredActionsFile) | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not require fresh TOTP enrollment for $username." }

    $temporaryPassword = New-TemporaryPassword
    Invoke-ResearchCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'set-password', '-r', $realm, '--userid', $user.id, '--new-password', $temporaryPassword, '--temporary') | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not set a new one-time password for $username." }
    $newCredentials.Add("$username | $temporaryPassword | one-time password; set a private replacement and configure TOTP at first sign-in")
}

$header = @(
    '# One-time study-account credentials. Do not email, commit, upload, or paste this file into chat.',
    '# Deliver each line only to its intended account holder through the approved secure process.',
    '# Delete the applicable line only after the participant has changed the password and completed TOTP enrollment, subject to the approved retention procedure.',
    ''
)
$existingLines = if (Test-Path -LiteralPath $credentialFile -PathType Leaf) { Get-Content -LiteralPath $credentialFile } else { $header }
$accountPattern = ($accounts | ForEach-Object { [regex]::Escape($_) }) -join '|'
$retainedLines = @($existingLines | Where-Object { $_ -notmatch "^(?:$accountPattern)\s*\|" })
[IO.File]::WriteAllLines($credentialFile, [string[]]($retainedLines + $newCredentials), [Text.UTF8Encoding]::new($false))

Write-Host "Reset first-access state for $($accounts.Count) account(s). New one-time credentials were stored only in research/runtime/initial-credentials.txt and were not printed."
