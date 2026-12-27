$ErrorActionPreference = "Stop"
$baseUrl = if ($args[0]) { $args[0].TrimEnd('/') } else { "http://127.0.0.1:8000" }

function Assert-Response {
    param([string]$Url)
    $response = Invoke-RestMethod -Uri $Url -Method Get -TimeoutSec 10
    if ($null -eq $response) { throw "Empty response from $Url" }
    Write-Host "PASS $Url"
}

Assert-Response "$baseUrl/health"
Assert-Response "$baseUrl/api/v1/overview"
Assert-Response "$baseUrl/api/v1/observability/health"
Assert-Response "$baseUrl/api/v1/evaluation/benchmarks"
Assert-Response "$baseUrl/api/v1/agents/a2a/cards"
Write-Host "AstraOS smoke tests passed."
