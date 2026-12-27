"""Module 8: AI Application Builder and API Management Center engine.

Provides an in-memory event bus/message queue, gRPC proto specification, lightweight
enterprise GraphQL schema metadata, and Kong/WSO2/MuleSoft/Apigee/Okta adapter profiles.
"""
from __future__ import annotations

import uuid
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List

try:
    import redis
    _HAS_REDIS = True
except Exception:
    redis = None
    _HAS_REDIS = False


_EVENT_QUEUE: Deque[Dict[str, Any]] = deque(maxlen=100)
_REDIS_CLIENT = None


def configure_redis(redis_url: str) -> Dict[str, Any]:
    global _REDIS_CLIENT
    if not _HAS_REDIS:
        return {"available": False, "reason": "redis package is not installed", "backend": "memory"}
    try:
        _REDIS_CLIENT = redis.Redis.from_url(redis_url, decode_responses=True)
        _REDIS_CLIENT.ping()
        return {"available": True, "backend": "redis", "url": redis_url}
    except Exception as exc:
        _REDIS_CLIENT = None
        return {"available": False, "reason": str(exc), "backend": "memory"}


def check_redis_status(redis_url: str) -> Dict[str, Any]:
    if _REDIS_CLIENT:
        try:
            _REDIS_CLIENT.ping()
            return {"available": True, "backend": "redis", "url": redis_url}
        except Exception:
            pass
    return {"available": False, "backend": "memory", "url": redis_url}


def publish_event(topic: str, payload: Dict[str, Any], source: str = "astraos-api") -> Dict[str, Any]:
    event = {
        "id": str(uuid.uuid4()),
        "topic": topic,
        "source": source,
        "payload": payload,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "queued",
    }
    _EVENT_QUEUE.appendleft(event)
    if _REDIS_CLIENT:
        try:
            import json
            _REDIS_CLIENT.lpush("astraos_events", json.dumps(event))
            _REDIS_CLIENT.ltrim("astraos_events", 0, 99)
        except Exception:
            pass
    return event


def list_events(limit: int = 25) -> List[Dict[str, Any]]:
    return list(_EVENT_QUEUE)[:limit]


def get_gateway_adapters() -> List[Dict[str, Any]]:
    return [
        {"platform": "Kong", "open_source_mode": "Open-Source Compatible", "capabilities": ["Rate Limiting", "JWT Plugin", "Key Auth", "Prometheus"], "status": "adapter_ready"},
        {"platform": "WSO2 API Manager", "open_source_mode": "Open-Source Compatible", "capabilities": ["OAuth2/OIDC", "Developer Portal", "Throttling", "Ballerina Hooks"], "status": "adapter_ready"},
        {"platform": "Apigee", "open_source_mode": "Architecture Adapter", "capabilities": ["Proxy Revisions", "Quota Policies", "API Analytics"], "status": "simulation"},
        {"platform": "MuleSoft Anypoint", "open_source_mode": "Architecture Adapter", "capabilities": ["API-Led Connectivity", "Experience/Process/System Layers"], "status": "simulation"},
        {"platform": "Okta", "open_source_mode": "Keycloak OIDC Equivalent", "capabilities": ["SSO", "OIDC Discovery", "RBAC Claims", "MFA Policies"], "status": "mapped_to_keycloak"},
    ]


GRPC_PROTO_SPEC = '''syntax = "proto3";
package astraos.inference.v1;

service InferenceService {
  rpc Generate (GenerateRequest) returns (GenerateResponse);
  rpc StreamGenerate (GenerateRequest) returns (stream GenerateChunk);
}

message GenerateRequest {
  string model = 1;
  string prompt = 2;
  bool use_cache = 3;
}

message GenerateResponse {
  string model = 1;
  string text = 2;
  int32 tokens_in = 3;
  int32 tokens_out = 4;
  float latency_ms = 5;
}

message GenerateChunk {
  string token = 1;
  bool done = 2;
}
'''
