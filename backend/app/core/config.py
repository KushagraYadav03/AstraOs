"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]  # c:\Users\kusha\AstraOS
load_dotenv(BASE_DIR / ".env")


def _split_csv(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass
class Settings:
    app_name: str = os.getenv("APP_NAME", "AstraOS")
    app_version: str = "1.0.0"
    app_env: str = os.getenv("APP_ENV", "development")
    app_debug: bool = os.getenv("APP_DEBUG", "true").lower() == "true"
    api_prefix: str = os.getenv("API_PREFIX", "/api/v1")

    # Security / JWT
    secret_key: str = os.getenv(
        "SECRET_KEY", "astraos-local-dev-secret-change-in-production-9f8e7d6c5b4a"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120")
    )

    # Database
    database_url: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'data' / 'astraos.db').as_posix()}",
    )

    # Optional external integrations
    qdrant_url: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_default_model: str = os.getenv("OLLAMA_DEFAULT_MODEL", "llama3.2:3b")
    vllm_url: str = os.getenv("VLLM_URL", "http://127.0.0.1:8001")

    # IAM / Keycloak
    keycloak_url: str = os.getenv("KEYCLOAK_URL", "http://localhost:8080")
    keycloak_realm: str = os.getenv("KEYCLOAK_REALM", "astraos")
    keycloak_client_id: str = os.getenv("KEYCLOAK_CLIENT_ID", "astraos-dashboard")

    # Observability
    prometheus_enabled: bool = os.getenv("PROMETHEUS_ENABLED", "true").lower() == "true"
    otel_exporter_endpoint: str = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    langfuse_host: str = os.getenv("LANGFUSE_HOST", "http://localhost:3000")

    # CORS
    cors_origins: List[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
            )
        )
    )

    base_dir: Path = BASE_DIR
    data_dir: Path = BASE_DIR / "data"
    uploads_dir: Path = BASE_DIR / "data" / "uploads"


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.uploads_dir.mkdir(parents=True, exist_ok=True)
