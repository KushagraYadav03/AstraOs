"""Modules 9 & 10: Cloud, Deployment, and Distributed Systems Center engine.

Generates Kubernetes/Minikube YAML manifests, simulates load balancing & circuit breakers,
exposes service discovery state, and documents AWS/Azure/GCP compatible local adapters.
"""
from __future__ import annotations

import json
import random
import re
from typing import Any, Dict, List


def generate_k8s_manifest(service_name: str, image_tag: str = "astraos/backend:1.0.0", port: int = 8000, replicas: int = 2) -> str:
    safe_name = service_name.lower().replace("_", "-").replace(" ", "-")
    return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {safe_name}
  namespace: astraos
  labels:
    app: {safe_name}
    managed-by: astraos-cloud-lab
spec:
  replicas: {replicas}
  selector:
    matchLabels:
      app: {safe_name}
  template:
    metadata:
      labels:
        app: {safe_name}
    spec:
      containers:
        - name: {safe_name}
          image: {image_tag}
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: {port}
          readinessProbe:
            httpGet:
              path: /health
              port: {port}
            initialDelaySeconds: 5
            periodSeconds: 10
          resources:
            requests:
              cpu: "100m"
              memory: "256Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
---
apiVersion: v1
kind: Service
metadata:
  name: {safe_name}-svc
  namespace: astraos
spec:
  selector:
    app: {safe_name}
  ports:
    - protocol: TCP
      port: {port}
      targetPort: {port}
  type: ClusterIP
"""


def get_cloud_adapters() -> List[Dict[str, Any]]:
    return [
        {"cloud": "AWS", "service": "Amazon Bedrock", "local_equivalent": "Ollama + AstraOS Inference Router", "status": "local_adapter"},
        {"cloud": "AWS", "service": "Amazon AgentCore", "local_equivalent": "LangGraph + MCP/A2A Agent Studio", "status": "local_adapter"},
        {"cloud": "AWS", "service": "ECS / Lambda", "local_equivalent": "Docker Compose / FastAPI Async Workers", "status": "local_adapter"},
        {"cloud": "Azure", "service": "Azure AI Foundry", "local_equivalent": "Model Studio + Evaluation + Observability", "status": "local_adapter"},
        {"cloud": "Azure", "service": "Azure Web Apps", "local_equivalent": "Nginx + Uvicorn Container", "status": "local_adapter"},
        {"cloud": "GCP", "service": "Vertex AI", "local_equivalent": "Training Lab + Model Registry + RAG Engine", "status": "local_adapter"},
        {"cloud": "GCP", "service": "Google Cloud Run", "local_equivalent": "Minikube / Local Kubernetes Autoscaler", "status": "local_adapter"},
    ]


def generate_offline_cloud_config(
    target: str,
    service_name: str,
    image_tag: str,
    port: int,
) -> Dict[str, str]:
    if target not in {"azure-web-app", "cloud-run", "ecs", "lambda"}:
        raise ValueError(f"Unsupported offline deployment target: {target}")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", service_name):
        raise ValueError("service_name must be a lowercase DNS-compatible name.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/@-]{0,254}", image_tag):
        raise ValueError("image_tag contains unsupported characters.")
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535.")

    if target == "cloud-run":
        config = f"""apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: {service_name}
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/minScale: "0"
    spec:
      containers:
        - image: {image_tag}
          ports:
            - containerPort: {port}
"""
        output_format = "yaml"
    elif target == "azure-web-app":
        config = f"""param location string = resourceGroup().location
param appName string = '{service_name}'
param containerImage string = '{image_tag}'
param containerPort int = {port}

resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {{
  name: '${{appName}}-plan'
  location: location
  kind: 'linux'
  sku: {{
    name: 'B1'
    tier: 'Basic'
  }}
  properties: {{
    reserved: true
  }}
}}

resource app 'Microsoft.Web/sites@2023-12-01' = {{
  name: appName
  location: location
  kind: 'app,linux,container'
  properties: {{
    serverFarmId: plan.id
    siteConfig: {{
      linuxFxVersion: 'DOCKER|${{containerImage}}'
      appSettings: [
        {{
          name: 'WEBSITES_PORT'
          value: '${{containerPort}}'
        }}
      ]
    }}
  }}
}}
"""
        output_format = "bicep"
    elif target == "ecs":
        config = json.dumps({
            "family": service_name,
            "networkMode": "awsvpc",
            "requiresCompatibilities": ["FARGATE"],
            "cpu": "256",
            "memory": "512",
            "containerDefinitions": [{
                "name": service_name,
                "image": image_tag,
                "essential": True,
                "portMappings": [{
                    "containerPort": port,
                    "protocol": "tcp",
                }],
            }],
        }, indent=2)
        output_format = "json"
    else:
        lambda_logical_id = "".join(part.capitalize() for part in service_name.split("-")) + "Function"
        config = json.dumps({
            "AWSTemplateFormatVersion": "2010-09-09",
            "Description": "Offline-generated container image Lambda template; deployment is not performed.",
            "Resources": {
                lambda_logical_id: {
                    "Type": "AWS::Lambda::Function",
                    "Properties": {
                        "PackageType": "Image",
                        "Code": {"ImageUri": image_tag},
                        "Role": {"Fn::Sub": "${LambdaExecutionRoleArn}"},
                        "Timeout": 30,
                        "Environment": {"Variables": {"PORT": str(port)}},
                    },
                },
            },
            "Parameters": {
                "LambdaExecutionRoleArn": {
                    "Type": "String",
                    "Description": "Supply an execution role only if deploying outside this offline generator.",
                },
            },
        }, indent=2)
        output_format = "json"

    return {
        "target": target,
        "format": output_format,
        "config": config,
        "execution": "offline_only_not_deployed",
        "billing": "none_for_generation_manual_deployment_may_charge",
    }


def simulate_distributed_system(
    requests_count: int = 24,
    replicas: int = 3,
    strategy: str = "round_robin",
    failure_rate: float = 0.15,
) -> Dict[str, Any]:
    rng = random.Random(42)
    nodes = [{"id": f"pod-{i+1}", "served": 0, "errors": 0, "circuit": "closed", "consec_failures": 0} for i in range(max(1, min(replicas, 8)))]
    dropped = 0
    for req_i in range(max(1, min(requests_count, 200))):
        healthy = [n for n in nodes if n["circuit"] != "open"]
        if not healthy:
            dropped += 1
            continue
        if strategy == "least_connections":
            target = min(healthy, key=lambda n: n["served"])
        elif strategy == "random":
            target = rng.choice(healthy)
        else:
            target = healthy[req_i % len(healthy)]

        failed = rng.random() < failure_rate
        target["served"] += 1
        if failed:
            target["errors"] += 1
            target["consec_failures"] += 1
            if target["consec_failures"] >= 3:
                target["circuit"] = "open"
        else:
            target["consec_failures"] = 0

    return {
        "strategy": strategy,
        "requests_sent": requests_count,
        "requests_dropped_circuit_open": dropped,
        "failure_rate_injected": failure_rate,
        "nodes": nodes,
        "availability_pct": round(((requests_count - dropped) / max(requests_count, 1)) * 100, 1),
    }
