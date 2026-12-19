param(
    [ValidateRange(1, 1000)][int]$Requests = 10,
    [string]$BaseUrl = 'http://localhost',
    [ValidateRange(1, 60000)][int]$MaxP95Milliseconds = 1500
)

$ErrorActionPreference = 'Stop'

function Measure-Route {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][int]$ExpectedStatus,
        [string[]]$Headers = @()
    )
    $samples = @()
    foreach ($unused in 1..$Requests) {
        $arguments = @('-sS', '-o', 'NUL', '-w', '%{http_code} %{time_total}')
        foreach ($header in $Headers) { $arguments += @('-H', $header) }
        $arguments += "$BaseUrl$Path"
        $result = [string](& curl.exe @arguments)
        if ($LASTEXITCODE -ne 0) { throw "curl failed for $Path" }
        $parts = $result.Trim() -split '\s+'
        if ($parts.Count -ne 2 -or [int]$parts[0] -ne $ExpectedStatus) {
            throw "Expected HTTP $ExpectedStatus from $Path but received '$result'"
        }
        $samples += [math]::Round(([double]$parts[1]) * 1000, 2)
    }
    $ordered = @($samples | Sort-Object)
    $p95Index = [math]::Ceiling($ordered.Count * 0.95) - 1
    [pscustomobject]@{
        path = $Path
        expected_status = $ExpectedStatus
        requests = $ordered.Count
        median_ms = $ordered[[math]::Floor(($ordered.Count - 1) / 2)]
        p95_ms = $ordered[$p95Index]
    }
}

$health = Measure-Route -Path '/api/v1/health/live' -ExpectedStatus 200
# A syntactically valid but nonexistent opaque session exercises the edge,
# Envoy ext_authz adapter, and API's fail-closed inactive-session decision.
$gateway = Measure-Route -Path '/protected/documents/' -ExpectedStatus 403 -Headers @('Cookie: zt_session=00000000-0000-0000-0000-000000000000')

$results = @($health, $gateway)
$results | Format-Table -AutoSize
if (($results | Measure-Object -Property p95_ms -Maximum).Maximum -gt $MaxP95Milliseconds) {
    throw "P95 latency exceeded the local smoke threshold of $MaxP95Milliseconds ms"
}
Write-Host 'Local performance smoke check passed. This is not a capacity or production load certification.'
