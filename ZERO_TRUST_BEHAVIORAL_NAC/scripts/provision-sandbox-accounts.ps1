$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $root 'sandbox\runtime\.env'
$overlay = Join-Path $root 'infra\sandbox\compose.sandbox.yaml'
$credentialFile = Join-Path $root 'sandbox\runtime\initial-credentials.txt'
if (-not (Test-Path -LiteralPath $envFile)) { throw 'Initialize the sandbox first.' }
$cfg = @{}; Get-Content $envFile | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { $cfg[$matches[1]] = $matches[2] } }
function Invoke-Sandbox([string[]]$composeArgs) { & docker compose --project-name ztbnac-sandbox --env-file $envFile -f (Join-Path $root 'compose.yaml') -f $overlay @composeArgs }
Invoke-Sandbox @('exec','-T','-e',"KCADM_USERNAME=$($cfg.KEYCLOAK_BOOTSTRAP_ADMIN_USERNAME)",'-e',"KCADM_PASSWORD=$($cfg.KEYCLOAK_BOOTSTRAP_ADMIN_PASSWORD)",'keycloak','sh','-c','/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080/idp --realm master --user "$KCADM_USERNAME" --password "$KCADM_PASSWORD" >/dev/null') | Out-Null

function Get-DemoUser([string]$username) {
  $raw = @(Invoke-Sandbox @('exec','-T','keycloak','/opt/keycloak/bin/kcadm.sh','get','users','-r','zero-trust-nac','-q',"username=$username",'-q','exact=true'))
  $json = [string]::Join("`n", $raw)
  if ([string]::IsNullOrWhiteSpace($json)) { return $null }
  $users = @($json | ConvertFrom-Json)
  return @($users | Where-Object { $_.username -ieq $username } | Select-Object -First 1)
}

$lines = @('# One-time sandbox-only credentials. Do not email, commit, upload, or paste this file into chat.')
foreach ($name in @('D01','D02')) {
  $user = Get-DemoUser $name
  if (-not $user) {
    Invoke-Sandbox @('exec','-T','keycloak','/opt/keycloak/bin/kcadm.sh','create','users','-r','zero-trust-nac','-s',"username=$name",'-s','enabled=true') | Out-Null
    $deadline = (Get-Date).AddSeconds(30)
    do {
      Start-Sleep -Milliseconds 500
      $user = Get-DemoUser $name
    } while (-not $user -and (Get-Date) -lt $deadline)
  }
  if (-not $user) { throw "Could not read $name after creating it." }
  $id = $user.id; Invoke-Sandbox @('exec','-T','keycloak','/opt/keycloak/bin/kcadm.sh','add-roles','-r','zero-trust-nac','--uid',$id,'--rolename','participant') | Out-Null
  $bytes = New-Object byte[] 24; $rng=[Security.Cryptography.RandomNumberGenerator]::Create(); try{$rng.GetBytes($bytes)}finally{$rng.Dispose()}; $password=[Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+','-').Replace('/','_')
  Invoke-Sandbox @('exec','-T','keycloak','/opt/keycloak/bin/kcadm.sh','set-password','-r','zero-trust-nac','--userid',$id,'--new-password',$password,'--temporary') | Out-Null
  $lines += "$name | $password | one-time sandbox password; replace and configure TOTP"
}
$lines | Set-Content -LiteralPath $credentialFile -Encoding utf8
Write-Host 'Provisioned D01 and D02. Credentials were written only to the ignored sandbox register.'
