[CmdletBinding(DefaultParameterSetName = 'List')]
param(
    [Parameter(ParameterSetName = 'List')]
    [switch]$ListRecent,

    [Parameter(ParameterSetName = 'Record', Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')]
    [string]$WindowId,

    [Parameter(ParameterSetName = 'Record', Mandatory = $true)]
    [ValidateSet('D01', 'D02')]
    [string]$ClaimedAccount,

    [Parameter(ParameterSetName = 'Record', Mandatory = $true)]
    [ValidateSet('D01', 'D02')]
    [string]$OperatorAccount,

    [Parameter(ParameterSetName = 'Record', Mandatory = $true)]
    [ValidateSet('genuine', 'impostor')]
    [string]$GroundTruth
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $root 'sandbox\runtime'
$envFile = Join-Path $runtime '.env'
$register = Join-Path $runtime 'supervised-session-labels.jsonl'
if (-not (Test-Path -LiteralPath $envFile)) { throw 'Initialize the sandbox before recording labels.' }
$cfg = @{}
Get-Content -LiteralPath $envFile | ForEach-Object {
    if ($_ -match '^([^=]+)=(.*)$') { $cfg[$matches[1]] = $matches[2] }
}

function Invoke-Sandbox([string[]]$composeArgs) {
    & docker compose --project-name ztbnac-sandbox --env-file $envFile -f (Join-Path $root 'compose.yaml') @composeArgs
    if ($LASTEXITCODE -ne 0) { throw 'Sandbox command failed.' }
}

function Get-WindowRecord([string]$id) {
    $query = "select bw.id, bw.session_id, u.idp_subject, bw.task, bw.synthetic, bw.measured_at from behavior_windows bw join users u on u.id = bw.user_id where bw.id = '$id';"
    $line = Invoke-Sandbox @('exec', '-T', 'postgres', 'psql', '-U', 'ztbnac', '-d', 'ztbnac', '-t', '-A', '-F', '|', '-c', $query)
    $line = @($line | Where-Object { $_ -and $_.Trim() }) | Select-Object -First 1
    if (-not $line) { throw 'No sandbox behaviour window matched WindowId.' }
    $parts = $line -split '\|'
    if ($parts.Count -ne 6) { throw 'Sandbox window lookup returned an unexpected record.' }
    return [pscustomobject]@{
        window_id = $parts[0].Trim()
        session_id = $parts[1].Trim()
        idp_subject = $parts[2].Trim()
        task = $parts[3].Trim()
        synthetic = $parts[4].Trim().ToLowerInvariant()
        measured_at = $parts[5].Trim()
    }
}

function Get-DemoAccountSubjects {
    $users = Invoke-Sandbox @(
        'exec', '-T',
        '-e', "KCADM_USERNAME=$($cfg.KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME)",
        '-e', "KCADM_PASSWORD=$($cfg.KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD)",
        'keycloak', 'sh', '-c',
        '/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080/idp --realm master --user "$KCADM_USERNAME" --password "$KCADM_PASSWORD" >/dev/null; /opt/keycloak/bin/kcadm.sh get users -r zero-trust-nac --offset 0 --limit 100'
    ) | ConvertFrom-Json
    $subjects = @{}
    foreach ($name in @('D01', 'D02')) {
        $match = @($users | Where-Object { $_.username -ieq $name }) | Select-Object -First 1
        if (-not $match) { throw "Sandbox account $name was not found." }
        $subjects[$name] = $match.id
    }
    return $subjects
}

if ($PSCmdlet.ParameterSetName -eq 'List') {
    $query = "select bw.id, bw.session_id, bw.task, bw.measured_at from behavior_windows bw where bw.synthetic = true order by bw.measured_at desc limit 20;"
    Write-Host 'Recent synthetic sandbox windows only. Do not label the existing practice windows retrospectively.'
    Invoke-Sandbox @('exec', '-T', 'postgres', 'psql', '-U', 'ztbnac', '-d', 'ztbnac', '-P', 'pager=off', '-c', $query)
    exit 0
}

if (($GroundTruth -eq 'genuine' -and $ClaimedAccount -ne $OperatorAccount) -or ($GroundTruth -eq 'impostor' -and $ClaimedAccount -eq $OperatorAccount)) {
    throw 'Ground truth is inconsistent with claimed and operator accounts.'
}

$window = Get-WindowRecord $WindowId
if ($window.synthetic -ne 't' -and $window.synthetic -ne 'true') { throw 'Only synthetic sandbox windows can be labelled by this script.' }
$accountSubjects = Get-DemoAccountSubjects
if ($window.idp_subject -ne $accountSubjects[$ClaimedAccount]) { throw 'The selected window does not belong to ClaimedAccount.' }

if (Test-Path -LiteralPath $register) {
    $existing = Get-Content -LiteralPath $register | ForEach-Object { $_ | ConvertFrom-Json }
    if ($existing.window_id -contains $window.window_id) { throw 'This window already has a sandbox label.' }
}

$record = [ordered]@{
    window_id = $window.window_id
    session_id = $window.session_id
    claimed_account = $ClaimedAccount
    operator_account = $OperatorAccount
    ground_truth = $GroundTruth
    task = $window.task
    measured_at = $window.measured_at
    recorded_at = (Get-Date).ToUniversalTime().ToString('o')
    scope = 'synthetic-supervised-sandbox-only'
}
($record | ConvertTo-Json -Compress) | Add-Content -LiteralPath $register -Encoding utf8
Write-Host "Recorded a $GroundTruth synthetic sandbox label for window $($window.window_id)."
Write-Host 'This local record does not train, promote, or activate any model.'
