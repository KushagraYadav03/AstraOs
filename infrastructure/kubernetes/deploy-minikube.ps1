$ErrorActionPreference = "Stop"
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$manifest = Join-Path $root "infrastructure\kubernetes\astraos-stack.yaml"

if (-not (Get-Command minikube -ErrorAction SilentlyContinue)) {
    throw "Minikube is not installed or not available in PATH."
}
if (-not (Get-Command kubectl -ErrorAction SilentlyContinue)) {
    throw "kubectl is not installed or not available in PATH."
}

minikube start
kubectl apply -f $manifest
kubectl -n astraos rollout status deployment/astraos-backend --timeout=180s
kubectl -n astraos rollout status deployment/astraos-frontend --timeout=180s
minikube service astraos-frontend-svc -n astraos --url
