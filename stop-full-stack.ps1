$ErrorActionPreference = "Stop"
$compose = Join-Path $PSScriptRoot "infrastructure\docker\docker-compose.yml"
docker compose -f $compose down
