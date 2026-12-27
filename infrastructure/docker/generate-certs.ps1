$ErrorActionPreference = "Stop"
$certDir = Join-Path $PSScriptRoot "certs"
New-Item -ItemType Directory -Force -Path $certDir | Out-Null

$openssl = Get-Command openssl -ErrorAction SilentlyContinue
if (-not $openssl) {
    throw "OpenSSL is required to generate local AstraOS TLS certificates."
}

$cert = Join-Path $certDir "astraos.crt"
$key = Join-Path $certDir "astraos.key"
& openssl req -x509 -nodes -newkey rsa:2048 -days 365 `
    -keyout $key `
    -out $cert `
    -subj "/CN=localhost/O=AstraOS Local Development"

Write-Host "Generated local development certificate: $cert"
