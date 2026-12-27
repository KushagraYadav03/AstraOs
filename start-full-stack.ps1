$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$compose = Join-Path $root "infrastructure\docker\docker-compose.yml"
$certScript = Join-Path $root "infrastructure\docker\generate-certs.ps1"

if (-not (Test-Path (Join-Path $root "infrastructure\docker\certs\astraos.crt"))) {
    & $certScript
}

docker compose -f $compose up -d --build
Write-Host "Waiting for AstraOS backend..."
curl.exe -fsS --retry 20 --retry-delay 2 http://localhost:8000/health | Out-Null

Write-Host "AstraOS is available at:"
Write-Host "  Frontend: http://localhost:5173"
Write-Host "  Backend:  http://localhost:8000/docs"
Write-Host "  HTTPS:    https://localhost"
Write-Host "  Grafana:  http://localhost:3001"
