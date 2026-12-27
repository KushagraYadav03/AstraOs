"""Modules 9 & 10: Cloud, Deployment, and Distributed Systems Center engine.

Generates Kubernetes/Minikube YAML manifests, simulates load balancing & circuit breakers,
exposes service discovery state, and documents AWS/Azure/GCP compatible local adapters.
"""
from __future__ import annotations

import random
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
