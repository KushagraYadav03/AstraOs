"""Module 14: Identity & Access Management (IAM) Center engine.

Provides OpenID Connect discovery metadata, RBAC policy evaluation, and a ready-to-import
Keycloak realm JSON configuration for zero-budget self-hosted SSO.
"""
from __future__ import annotations

from typing import Any, Dict, List


def build_oidc_discovery(issuer: str) -> Dict[str, Any]:
    base = issuer.rstrip("/")
    return {
        "issuer": base,
        "authorization_endpoint": f"{base}/api/v1/iam/oauth/authorize",
        "token_endpoint": f"{base}/api/v1/iam/oauth/token",
        "userinfo_endpoint": f"{base}/api/v1/iam/me",
        "jwks_uri": f"{base}/api/v1/iam/.well-known/jwks.json",
        "response_types_supported": ["code", "token"],
        "subject_types_supported": ["public"],
        "id_token_signing_alg_values_supported": ["HS256"],
        "scopes_supported": ["openid", "profile", "email", "roles"],
        "grant_types_supported": ["password", "authorization_code", "refresh_token"],
        "claims_supported": ["sub", "role", "permissions", "iss", "iat", "exp"],
    }


def export_keycloak_realm(realm_name: str = "astraos", client_id: str = "astraos-dashboard") -> Dict[str, Any]:
    return {
        "realm": realm_name,
        "enabled": True,
        "displayName": "AstraOS Enterprise AI Operating System",
        "sslRequired": "external",
        "registrationAllowed": False,
        "loginWithEmailAllowed": True,
        "roles": {
            "realm": [
                {"name": "admin", "description": "Full administrative access across all 15 AstraOS modules."},
                {"name": "developer", "description": "Build, train, evaluate, scan, and orchestrate AI workloads."},
                {"name": "viewer", "description": "Read-only dashboard, model catalog, and observability access."},
            ]
        },
        "clients": [
            {
                "clientId": client_id,
                "enabled": True,
                "publicClient": True,
                "protocol": "openid-connect",
                "redirectUris": ["http://localhost:5173/*", "http://127.0.0.1:5173/*"],
                "webOrigins": ["http://localhost:5173", "http://127.0.0.1:5173"],
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": True,
            }
        ],
    }


def check_permission(user_permissions: List[str], required: str) -> Dict[str, Any]:
    granted = "platform:admin" in user_permissions or required in user_permissions
    return {
        "required_permission": required,
        "granted": granted,
        "matched_via": "platform:admin" if "platform:admin" in user_permissions and required != "platform:admin" else required if granted else None,
    }
