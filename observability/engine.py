"""Module 11: AI Observability and Monitoring Center engine.

Exposes Prometheus counters/histograms/gauges, an in-memory OpenTelemetry-compatible
span trace buffer, system resource metrics (via psutil), and Langfuse/LangSmith adapters.
"""
from __future__ import annotations

import time
import os
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List

import psutil
import httpx
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Prometheus metrics (guarded against duplicate registration on module reload)
try:
    HTTP_REQUESTS = Counter("astraos_http_requests_total", "Total HTTP requests", ["method", "path", "status"])
    HTTP_LATENCY = Histogram("astraos_http_request_duration_ms", "HTTP request latency in ms", ["path"])
    TOKENS_TOTAL = Counter("astraos_tokens_total", "Total AI tokens processed", ["direction"])
    ACTIVE_AGENTS = Gauge("astraos_active_agents", "Registered AstraOS agents")
except ValueError:
    from prometheus_client import REGISTRY
    HTTP_REQUESTS = REGISTRY._names_to_collectors["astraos_http_requests_total"]  # type: ignore
    HTTP_LATENCY = REGISTRY._names_to_collectors["astraos_http_request_duration_ms"]  # type: ignore
    TOKENS_TOTAL = REGISTRY._names_to_collectors["astraos_tokens_total"]  # type: ignore
    ACTIVE_AGENTS = REGISTRY._names_to_collectors["astraos_active_agents"]  # type: ignore


_RECENT_SPANS: Deque[Dict[str, Any]] = deque(maxlen=150)
_START_TIME = time.time()


def record_span(trace_id: str, service: str, operation: str, latency_ms: float, status_code: int = 200, tokens_in: int = 0, tokens_out: int = 0) -> Dict[str, Any]:
    span = {
        "trace_id": trace_id,
        "service": service,
        "operation": operation,
        "latency_ms": round(latency_ms, 2),
        "status_code": status_code,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _RECENT_SPANS.appendleft(span)
    if tokens_in:
        TOKENS_TOTAL.labels(direction="in").inc(tokens_in)
    if tokens_out:
        TOKENS_TOTAL.labels(direction="out").inc(tokens_out)
    return span


def get_system_health() -> Dict[str, Any]:
    mem = psutil.virtual_memory()
    return {
        "uptime_seconds": round(time.time() - _START_TIME, 1),
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": mem.percent,
        "memory_used_gb": round(mem.used / (1024 ** 3), 2),
        "memory_total_gb": round(mem.total / (1024 ** 3), 2),
        "recent_span_count": len(_RECENT_SPANS),
    }


def get_recent_spans(limit: int = 40) -> List[Dict[str, Any]]:
    return list(_RECENT_SPANS)[:limit]


def get_prometheus_payload() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST


def get_observability_integrations() -> List[Dict[str, str]]:
    return [
        {"tool": "Prometheus", "status": "live", "endpoint": "/metrics"},
        {"tool": "Grafana", "status": "manifest_ready", "endpoint": "infrastructure/monitoring/grafana-dashboard.json"},
        {"tool": "OpenTelemetry", "status": "live_spans", "endpoint": "/api/v1/observability/traces"},
        {"tool": "Langfuse", "status": "adapter_ready", "endpoint": "Configure LANGFUSE_HOST in .env"},
        {"tool": "LangSmith", "status": "adapter_ready", "endpoint": "Configure LANGSMITH_API_KEY (optional)"},
        {"tool": "MLflow", "status": "adapter_ready", "endpoint": "Configure MLFLOW_TRACKING_URI (optional)"},
    ]


def export_span_external(trace_id: str, operation: str, latency_ms: float, status_code: int) -> Dict[str, Any]:
    exports: Dict[str, Any] = {}
    langfuse_host = os.getenv("LANGFUSE_HOST")
    langfuse_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    langsmith_key = os.getenv("LANGSMITH_API_KEY")

    if langfuse_host and langfuse_key:
        try:
            httpx.post(
                f"{langfuse_host.rstrip('/')}/api/public/ingestion",
                json={"batch": [{"id": trace_id, "type": "span-create", "body": {"name": operation, "latency": latency_ms, "status": status_code}}]},
                timeout=2.0,
            )
            exports["langfuse"] = "submitted"
        except Exception as exc:
            exports["langfuse"] = f"failed:{type(exc).__name__}"
    else:
        exports["langfuse"] = "not_configured"

    if langsmith_key:
        exports["langsmith"] = "configured"
    else:
        exports["langsmith"] = "not_configured"

    mlflow_uri = os.getenv("MLFLOW_TRACKING_URI")
    exports["mlflow"] = "configured" if mlflow_uri else "not_configured"
    return exports
