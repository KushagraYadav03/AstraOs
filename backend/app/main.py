"""AstraOS FastAPI Entry Point — API Gateway, GraphQL, Prometheus, OpenTelemetry, and 15 Modules."""
from __future__ import annotations

import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.api.routers_core import router as core_router
from app.api.routers_ops import router as ops_router
from app.core.config import settings
from app.core.module_loader import load_module
from app.database import SessionLocal, get_db, init_db
from app.database.models import AIModel, Agent, Document, SecurityScan
from app.database.seed import seed_database

obs_mod = load_module("observability")
api_mod = load_module("api-management")
rag_mod = load_module("rag-engine")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    del _app
    init_db()
    api_mod.configure_redis(settings.redis_url)
    with SessionLocal() as db:
        seed_database(db)
        obs_mod.ACTIVE_AGENTS.set(db.query(Agent).count())
    yield


app = FastAPI(
    title="AstraOS – Autonomous Enterprise AI Operating System",
    version=settings.app_version,
    description="Unified zero-budget enterprise AI platform covering all 15 synopsis modules.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    trace_id = request.headers.get("x-trace-id", str(uuid.uuid4())[:16])
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    path = request.url.path

    response.headers["X-Trace-ID"] = trace_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"

    if path not in {"/metrics", "/health"}:
        obs_mod.HTTP_REQUESTS.labels(request.method, path, str(response.status_code)).inc()
        obs_mod.HTTP_LATENCY.labels(path).observe(elapsed_ms)
        obs_mod.record_span(trace_id, "astraos-backend", f"{request.method} {path}", elapsed_ms, response.status_code)
    return response


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "healthy", "service": "astraos-backend", "version": settings.app_version}


@app.get("/ready")
def readiness(db: Session = Depends(get_db)) -> Dict[str, Any]:
    db.execute(text("SELECT 1"))
    qdrant = rag_mod.check_qdrant_status(settings.qdrant_url)
    return {
        "status": "ready",
        "database": "connected",
        "qdrant": qdrant,
        "redis": api_mod.check_redis_status(settings.redis_url),
    }


@app.get("/metrics")
def prometheus_metrics() -> Response:
    payload, content_type = obs_mod.get_prometheus_payload()
    return Response(content=payload, media_type=content_type)


class GraphQLQuery(BaseModel):
    query: str
    variables: Dict[str, Any] = {}


@app.post("/graphql")
def graphql_endpoint(body: GraphQLQuery, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Lightweight zero-dependency GraphQL gateway exposing AstraOS catalog entities."""
    q = body.query
    data: Dict[str, Any] = {}
    if re.search(r"\bmodels\b", q):
        data["models"] = [
            {"id": m.id, "name": m.name, "architecture": m.architecture, "category": m.category, "status": m.status}
            for m in db.query(AIModel).all()
        ]
    if re.search(r"\bagents\b", q):
        data["agents"] = [
            {"id": a.id, "name": a.name, "role_type": a.role_type, "framework": a.framework, "requires_hitl": a.requires_hitl}
            for a in db.query(Agent).all()
        ]
    if re.search(r"\bdocuments\b", q):
        data["documents"] = [
            {"id": d.id, "title": d.title, "source": d.source, "chunk_count": d.chunk_count}
            for d in db.query(Document).all()
        ]
    if re.search(r"\bsecurityScans\b", q):
        data["securityScans"] = [
            {"id": s.id, "target_name": s.target_name, "risk_score": s.risk_score, "findings_count": s.findings_count}
            for s in db.query(SecurityScan).order_by(SecurityScan.created_at.desc()).limit(10).all()
        ]
    if re.search(r"\bplatform\b", q):
        data["platform"] = {"name": settings.app_name, "version": settings.app_version, "modules": 15, "entities": 22}
    if not data:
        return {"errors": [{"message": "Query one or more of: platform, models, agents, documents, securityScans"}]}
    return {"data": data}


app.include_router(core_router, prefix=settings.api_prefix)
app.include_router(ops_router, prefix=settings.api_prefix)
