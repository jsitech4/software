param(
    [string]$Realm = 'zero-trust-nac',
    [string]$EnvFile = '.env',
    [string]$ProjectName = '',
    [string[]]$ComposeFiles = @()
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path $EnvFile)) {
    throw "Environment file was not found: $EnvFile"
}

$envText = Get-Content -Raw -LiteralPath $EnvFile
function Invoke-ConfiguredCompose {
    param([Parameter(Mandatory = $true)][string[]]$ComposeArguments)
    $dockerArguments = @('compose')
    if (-not [string]::IsNullOrWhiteSpace($ProjectName)) {
        $dockerArguments += @('--project-name', $ProjectName)
    }
    $dockerArguments += @('--env-file', $EnvFile, '-f', 'compose.yaml')
    foreach ($composeFile in $ComposeFiles) {
        $dockerArguments += @('-f', $composeFile)
    }
    & docker @dockerArguments @ComposeArguments
}
function Get-DotEnvValue([string]$Name, [string]$Default) {
    $match = [regex]::Match($envText, "(?m)^$([regex]::Escape($Name))=(.+)$")
    if ($match.Success -and -not [string]::IsNullOrWhiteSpace($match.Groups[1].Value)) {
        return $match.Groups[1].Value.Trim()
    }
    return $Default
}

$adminUser = Get-DotEnvValue 'KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME' 'local-admin'
$adminPassword = Get-DotEnvValue 'KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD' 'change-before-use'

# Wait for Keycloak and authenticate without printing the password or an access token.
$authenticated = $false
for ($attempt = 1; $attempt -le 30; $attempt++) {
    # kcadm emits a harmless login-status line on stderr even on success.
    $savedPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', '-e', "KCADM_USERNAME=$adminUser", '-e', "KCADM_PASSWORD=$adminPassword", 'keycloak', 'sh', '-c', '/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080/idp --realm master --user "$KCADM_USERNAME" --password "$KCADM_PASSWORD" >/dev/null') 2>$null | Out-Null
    $credentialExitCode = $LASTEXITCODE
    $ErrorActionPreference = $savedPreference
    if ($credentialExitCode -eq 0) {
        $authenticated = $true
        break
    }
    Start-Sleep -Seconds 2
}
if (-not $authenticated) {
    throw 'Could not authenticate to local Keycloak. Confirm it is healthy and the local bootstrap administrator values in .env are current.'
}

$executions = (Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', 'authentication/flows/browser/executions', '-r', $Realm) | ConvertFrom-Json)
$references = @{
    'Username Password Form' = 'pwd'
    'OTP Form'               = 'otp'
}

foreach ($displayName in $references.Keys) {
    $executionInfo = $executions | Where-Object { $_.displayName -eq $displayName } | Select-Object -First 1
    if (-not $executionInfo) {
        throw "Keycloak browser flow execution '$displayName' was not found in realm '$Realm'."
    }

    $execution = (Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', "authentication/executions/$($executionInfo.id)", '-r', $Realm) | ConvertFrom-Json)
    $config = @{
        alias = "$displayName AMR reference"
        config = @{ 'default.reference.value' = $references[$displayName] }
    } | ConvertTo-Json -Compress
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($config))
    $temporaryFile = "/tmp/amr-$($executionInfo.id).json"
    Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', 'sh', '-c', "echo $encoded | base64 -d > $temporaryFile")

    if ($execution.authenticatorConfig) {
        Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'update', "authentication/config/$($execution.authenticatorConfig)", '-r', $Realm, '-f', $temporaryFile)
    }
    else {
        Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'create', "authentication/executions/$($executionInfo.id)/config", '-r', $Realm, '-f', $temporaryFile)
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Could not configure the AMR reference for '$displayName'."
    }
}

$clients = (Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', 'clients', '-r', $Realm, '-q', 'clientId=participant-bff') | ConvertFrom-Json)
$client = $clients | Select-Object -First 1
if (-not $client) {
    throw "Keycloak client 'participant-bff' was not found in realm '$Realm'."
}

# The backend authorizes only roles present in the signed ID token. A realm role
# assigned in the Keycloak UI is not browser-trusted until this mapper emits it.
$roleMapperDefinition = @{
    name = 'realm-roles-id-token'
    protocol = 'openid-connect'
    protocolMapper = 'oidc-usermodel-realm-role-mapper'
    config = @{
        'claim.name' = 'realm_access.roles'
        'jsonType.label' = 'String'
        multivalued = 'true'
        'id.token.claim' = 'true'
        'access.token.claim' = 'true'
    }
}
$roleMapper = $roleMapperDefinition | ConvertTo-Json -Compress
$roleMapperEncoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($roleMapper))
$roleMapperFile = '/tmp/realm-roles-id-token.json'
Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', 'sh', '-c', "echo $roleMapperEncoded | base64 -d > $roleMapperFile")
$existingMappers = (Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'get', "clients/$($client.id)/protocol-mappers/models", '-r', $Realm) | ConvertFrom-Json)
$existingRoleMapper = $existingMappers | Where-Object { $_.name -eq 'realm-roles-id-token' } | Select-Object -First 1

# Keycloak 26.1 can throw an internal NullPointerException when asked to update
# an unchanged protocol mapper. Treat an already-correct mapper as configured;
# replace a mismatched mapper rather than relying on that defective update path.
$expectedMapperConfig = $roleMapperDefinition.config
$mapperMatches = $null -ne $existingRoleMapper
if ($mapperMatches -and [string]$existingRoleMapper.protocol -ne [string]$roleMapperDefinition.protocol) {
    $mapperMatches = $false
}
if ($mapperMatches -and [string]$existingRoleMapper.protocolMapper -ne [string]$roleMapperDefinition.protocolMapper) {
    $mapperMatches = $false
}
if ($mapperMatches) {
    foreach ($key in $expectedMapperConfig.Keys) {
        $actualValue = $existingRoleMapper.config.PSObject.Properties[$key].Value
        if ([string]$actualValue -ne [string]$expectedMapperConfig[$key]) {
            $mapperMatches = $false
            break
        }
    }
}

if ($mapperMatches) {
    Write-Host 'Existing participant BFF realm-role ID-token mapper is already correct.'
}
else {
    if ($existingRoleMapper) {
        Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'delete', "clients/$($client.id)/protocol-mappers/models/$($existingRoleMapper.id)", '-r', $Realm)
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not replace the participant BFF realm-role ID-token mapper.'
        }
    }
    Invoke-ConfiguredCompose -ComposeArguments @('exec', '-T', 'keycloak', '/opt/keycloak/bin/kcadm.sh', 'create', "clients/$($client.id)/protocol-mappers/models", '-r', $Realm, '-f', $roleMapperFile)
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not configure the participant BFF realm-role ID-token mapper.'
    }
}

Write-Host "Configured password/OTP AMR references and realm-role ID-token mapping for realm '$Realm'."
