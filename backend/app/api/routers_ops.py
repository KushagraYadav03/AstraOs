"""REST routers for Agents/MCP/A2A (M6-7), API Mgmt (M8), Cloud/Distributed (M9-10),
Observability (M11), Evaluation (M12), and Cybersecurity (M13).
"""
from __future__ import annotations

import statistics
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user, log_audit
from app.core.module_loader import load_module
from app.database import get_db
from app.database.models import (
    AIMemory,
    APIRegistration,
    Agent,
    AgentWorkflow,
    DeploymentRecord,
    Document,
    EmbeddingMetadata,
    EvaluationResult,
    MonitoringEvent,
    SecurityScan,
    ToolRegistration,
    VulnerabilityReport,
)

agent_mod = load_module("agent-studio")
api_mod = load_module("api-management")
cloud_mod = load_module("cloud-lab")
obs_mod = load_module("observability")
eval_mod = load_module("evaluation")
sec_mod = load_module("cybersecurity")
rag_mod = load_module("rag-engine")

router = APIRouter()


# ---------- Schemas ----------
class OrchestrateRequest(BaseModel):
    task: str
    agents: Optional[List[str]] = None


class WorkflowApprovalRequest(BaseModel):
    decision: str  # approved | rejected


class APIRegisterRequest(BaseModel):
    name: str
    path: str
    method: str = "GET"
    protocol: str = "REST"
    version: str = "v1"
    auth_mode: str = "JWT"
    rate_limit_rpm: int = 120
    gateway_adapter: str = "AstraOS Gateway"


class EventPublishRequest(BaseModel):
    topic: str
    payload: Dict[str, Any]


class ManifestRequest(BaseModel):
    service_name: str
    image_tag: str = "astraos/backend:1.0.0"
    port: int = 8000
    replicas: int = 2
    environment: str = "local-k8s"


class OfflineCloudConfigRequest(BaseModel):
    target: Literal["azure-web-app", "cloud-run", "ecs", "lambda"]
    service_name: str = Field(min_length=1, max_length=63)
    image_tag: str = Field(min_length=1, max_length=255)
    port: int = Field(default=8000, ge=1, le=65535)


class SimulateDistRequest(BaseModel):
    requests_count: int = 24
    replicas: int = 3
    strategy: str = "round_robin"
    failure_rate: float = 0.15


class RAGASEvalRequest(BaseModel):
    suite_name: str = "Custom RAGAS Eval"
    question: str
    context: str
    answer: str


class JudgeEvalRequest(BaseModel):
    suite_name: str = "LLM-as-a-Judge Eval"
    prompt: str
    response: str


class SecurityScanRequest(BaseModel):
    target_name: str = "inline-snippet"
    code: str


class PromptGuardRequest(BaseModel):
    prompt: str


class SandboxRequest(BaseModel):
    code: str
    timeout_seconds: int = 3


class BanditScanRequest(BaseModel):
    code: str
    timeout_seconds: int = 20


def _rag_callable(db: Session):
    def _run(query: str) -> Dict[str, Any]:
        embs = db.query(EmbeddingMetadata).all()
        docs = {d.id: d for d in db.query(Document).all()}
        chunks = [
            {
                "document_id": e.document_id,
                "title": docs[e.document_id].title if e.document_id in docs else "Document",
                "source": docs[e.document_id].source if e.document_id in docs else "upload",
                "chunk_index": e.chunk_index,
                "chunk_text": e.chunk_text,
            }
            for e in embs
        ]
        return rag_mod.hybrid_search(query, chunks, top_k=3)
    return _run


# ---------- Modules 6 & 7: Agents, LangGraph, MCP, A2A ----------
@router.get("/agents")
def list_agents(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(Agent).order_by(Agent.created_at.asc()).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "role_type": a.role_type,
            "description": a.description,
            "framework": a.framework,
            "tools": a.tools,
            "requires_hitl": a.requires_hitl,
            "status": a.status,
            "runs_count": a.runs_count,
        }
        for a in rows
    ]


@router.get("/agents/workflows")
def list_workflows(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(AgentWorkflow).order_by(AgentWorkflow.created_at.desc()).limit(25).all()
    return [
        {
            "id": w.id,
            "name": w.name,
            "task": w.task,
            "agents_involved": w.agents_involved,
            "steps": w.steps,
            "checkpoints": w.checkpoints,
            "approval_status": w.approval_status,
            "status": w.status,
            "result": w.result,
            "latency_ms": w.latency_ms,
            "created_at": w.created_at.isoformat(),
        }
        for w in rows
    ]


@router.post("/agents/orchestrate")
def orchestrate_agents(req: OrchestrateRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = agent_mod.orchestrate_workflow(
        task=req.task,
        requested_agents=req.agents,
        rag_fn=_rag_callable(db),
        security_fn=lambda code: sec_mod.scan_code(code, target_name="agent-task"),
        prompt_guard_fn=sec_mod.analyze_prompt_guardrails,
    )
    for agent_name in res["agents_involved"]:
        agent = db.query(Agent).filter(Agent.name == agent_name).first()
        if agent:
            agent.runs_count += 1
            agent.status = "idle"
    wf = AgentWorkflow(
        name=req.task[:80],
        task=req.task,
        agents_involved=res["agents_involved"],
        steps=res["steps"],
        checkpoints=res["checkpoints"],
        approval_status=res["approval_status"],
        result=res["result"],
        status=res["status"],
        latency_ms=res["latency_ms"],
    )
    db.add(wf)
    db.commit()
    db.refresh(wf)
    return {**res, "id": wf.id}


@router.post("/agents/workflows/{workflow_id}/approve")
def approve_workflow(
    workflow_id: str,
    req: WorkflowApprovalRequest,
    db: Session = Depends(get_db),
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
) -> Dict[str, Any]:
    wf = db.query(AgentWorkflow).filter(AgentWorkflow.id == workflow_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if req.decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")
    wf.approval_status = req.decision
    wf.status = "completed" if req.decision == "approved" else "rejected"
    db.commit()
    log_audit(db, user["username"] if user else "human-operator", f"workflow.{req.decision}", f"workflow:{workflow_id}")
    return {"id": wf.id, "approval_status": wf.approval_status, "status": wf.status}


@router.get("/agents/tools")
def list_tools(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(ToolRegistration).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "protocol": t.protocol,
            "description": t.description,
            "input_schema": t.input_schema,
            "requires_approval": t.requires_approval,
            "is_enabled": t.is_enabled,
            "call_count": t.call_count,
        }
        for t in rows
    ]


@router.post("/agents/mcp")
def mcp_jsonrpc(body: Dict[str, Any], db: Session = Depends(get_db)) -> Dict[str, Any]:
    tools = db.query(ToolRegistration).filter(ToolRegistration.is_enabled.is_(True)).all()
    reg_list = [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools]
    rag_exec = _rag_callable(db)

    handlers = {
        "rag_search": lambda args: rag_exec(str(args.get("query", "AstraOS"))),
        "security_scan": lambda args: sec_mod.scan_code(str(args.get("code", "")), str(args.get("target", "mcp-call"))),
        "prompt_guard": lambda args: sec_mod.analyze_prompt_guardrails(str(args.get("prompt", ""))),
        "memory_recall": lambda args: [
            {"key": m.key, "content": m.content, "type": m.memory_type}
            for m in db.query(AIMemory).limit(5).all()
        ] if isinstance(args, dict) else [],
        "stats_compute": lambda args: {
            "mean": statistics.mean(args.get("values", [0])),
            "median": statistics.median(args.get("values", [0])),
        } if args.get("values") else {"error": "Provide non-empty values array"},
    }
    resp = agent_mod.handle_mcp_jsonrpc(body, reg_list, handlers)
    if body.get("method") == "tools/call":
        t_name = (body.get("params") or {}).get("name")
        t_row = db.query(ToolRegistration).filter(ToolRegistration.name == t_name).first()
        if t_row:
            t_row.call_count += 1
            db.commit()
    return resp


@router.get("/agents/a2a/cards")
def a2a_agent_cards() -> List[Dict[str, Any]]:
    return agent_mod.build_a2a_agent_cards()


@router.get("/agents/frameworks")
def agent_frameworks() -> List[Dict[str, Any]]:
    return agent_mod.list_framework_adapters()


# ---------- Module 8: API Management ----------
@router.get("/apis")
def list_apis(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(APIRegistration).order_by(APIRegistration.created_at.asc()).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "path": a.path,
            "method": a.method,
            "protocol": a.protocol,
            "version": a.version,
            "auth_mode": a.auth_mode,
            "rate_limit_rpm": a.rate_limit_rpm,
            "gateway_adapter": a.gateway_adapter,
            "status": a.status,
        }
        for a in rows
    ]


@router.post("/apis")
def register_api(req: APIRegisterRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    api = APIRegistration(**req.model_dump())
    db.add(api)
    db.commit()
    db.refresh(api)
    return {"id": api.id, "name": api.name, "path": api.path}


@router.get("/apis/gateways")
def list_gateway_adapters() -> List[Dict[str, Any]]:
    return api_mod.get_gateway_adapters()


@router.get("/apis/grpc-proto", response_class=PlainTextResponse)
def get_grpc_proto() -> str:
    return api_mod.GRPC_PROTO_SPEC


@router.get("/apis/events")
def get_events() -> List[Dict[str, Any]]:
    return api_mod.list_events()


@router.post("/apis/events")
def publish_event(req: EventPublishRequest) -> Dict[str, Any]:
    return api_mod.publish_event(req.topic, req.payload)


# ---------- Modules 9 & 10: Cloud & Distributed Systems ----------
@router.get("/cloud/deployments")
def list_deployments(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(DeploymentRecord).order_by(DeploymentRecord.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "service_name": d.service_name,
            "environment": d.environment,
            "target_platform": d.target_platform,
            "image_tag": d.image_tag,
            "replicas": d.replicas,
            "status": d.status,
            "manifest_yaml": d.manifest_yaml,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]


@router.post("/cloud/manifests")
def create_k8s_manifest(req: ManifestRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    yaml_text = cloud_mod.generate_k8s_manifest(req.service_name, req.image_tag, req.port, req.replicas)
    rec = DeploymentRecord(
        service_name=req.service_name,
        environment=req.environment,
        target_platform="kubernetes-minikube",
        image_tag=req.image_tag,
        replicas=req.replicas,
        status="manifest_generated",
        manifest_yaml=yaml_text,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "service_name": rec.service_name, "manifest_yaml": yaml_text}


@router.get("/cloud/adapters")
def cloud_adapters() -> List[Dict[str, Any]]:
    return cloud_mod.get_cloud_adapters()


@router.post("/cloud/offline-config")
def create_offline_cloud_config(req: OfflineCloudConfigRequest) -> Dict[str, str]:
    try:
        return cloud_mod.generate_offline_cloud_config(
            req.target,
            req.service_name,
            req.image_tag,
            req.port,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/cloud/simulate-distributed")
def simulate_distributed(req: SimulateDistRequest) -> Dict[str, Any]:
    return cloud_mod.simulate_distributed_system(
        requests_count=req.requests_count,
        replicas=req.replicas,
        strategy=req.strategy,
        failure_rate=req.failure_rate,
    )


# ---------- Module 11: Observability ----------
@router.get("/observability/health")
def obs_health() -> Dict[str, Any]:
    return {
        "system": obs_mod.get_system_health(),
        "integrations": obs_mod.get_observability_integrations(),
    }


@router.get("/observability/traces")
def obs_traces(limit: int = 40, db: Session = Depends(get_db)) -> Dict[str, Any]:
    live_spans = obs_mod.get_recent_spans(limit)
    events = db.query(MonitoringEvent).order_by(MonitoringEvent.created_at.desc()).limit(limit).all()
    return {
        "live_spans": live_spans,
        "persisted_events": [
            {
                "trace_id": e.trace_id,
                "service": e.service,
                "operation": e.operation,
                "status_code": e.status_code,
                "latency_ms": e.latency_ms,
                "tokens_in": e.tokens_in,
                "tokens_out": e.tokens_out,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
    }


# ---------- Module 12: Evaluation ----------
@router.get("/evaluation/results")
def list_eval_results(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(EvaluationResult).order_by(EvaluationResult.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "suite_name": r.suite_name,
            "eval_type": r.eval_type,
            "target_name": r.target_name,
            "scores": r.scores,
            "overall_score": r.overall_score,
            "details": r.details,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/evaluation/ragas")
def eval_ragas(req: RAGASEvalRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = eval_mod.evaluate_ragas(req.question, req.context, req.answer)
    row = EvaluationResult(
        suite_name=req.suite_name,
        eval_type="ragas",
        target_name="AstraOS Hybrid RAG",
        scores=res["scores"],
        overall_score=res["overall_score"],
        details={"verdict": res["verdict"]},
    )
    db.add(row)
    db.commit()
    return {**res, "id": row.id}


@router.post("/evaluation/judge")
def eval_judge(req: JudgeEvalRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = eval_mod.evaluate_llm_judge(req.prompt, req.response)
    row = EvaluationResult(
        suite_name=req.suite_name,
        eval_type="llm_judge",
        target_name="Local Inference Output",
        scores=res["scores"],
        overall_score=res["overall_score"],
        details={"verdict": res["verdict"], "judge": res["judge"]},
    )
    db.add(row)
    db.commit()
    return {**res, "id": row.id}


@router.get("/evaluation/benchmarks")
def eval_benchmarks() -> List[Dict[str, Any]]:
    return eval_mod.run_benchmark_comparison()


# ---------- Module 13: Cybersecurity ----------
@router.get("/security/demo-target")
def security_demo_target() -> Dict[str, Any]:
    return {
        "target_name": "intentionally-vulnerable-demo.py",
        "notice": "Authorized synthetic test fixture for AstraOS Security Center demonstrations only.",
        "code": sec_mod.DEMO_VULNERABLE_CODE,
    }


@router.get("/security/tools")
def security_tools() -> List[Dict[str, str]]:
    return sec_mod.list_security_tools()


@router.get("/security/scans")
def list_security_scans(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    scans = db.query(SecurityScan).order_by(SecurityScan.created_at.desc()).limit(25).all()
    return [
        {
            "id": s.id,
            "target_name": s.target_name,
            "risk_score": s.risk_score,
            "severity_summary": s.severity_summary,
            "findings_count": s.findings_count,
            "status": s.status,
            "created_at": s.created_at.isoformat(),
            "findings": [
                {
                    "rule_id": v.rule_id,
                    "owasp_category": v.owasp_category,
                    "severity": v.severity,
                    "title": v.title,
                    "line_number": v.line_number,
                    "snippet": v.snippet,
                    "remediation": v.remediation,
                }
                for v in s.vulnerabilities
            ],
        }
        for s in scans
    ]


@router.post("/security/scan")
def run_security_scan(req: SecurityScanRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = sec_mod.scan_code(req.code, req.target_name)
    scan = SecurityScan(
        target_name=res["target_name"],
        scan_type="static+owasp",
        risk_score=res["risk_score"],
        severity_summary=res["severity_summary"],
        findings_count=res["findings_count"],
        status=res["status"],
    )
    db.add(scan)
    db.flush()
    for f in res["findings"]:
        db.add(VulnerabilityReport(scan_id=scan.id, **f))
    db.commit()
    return {**res, "id": scan.id}


@router.post("/security/prompt-guard")
def run_prompt_guard(req: PromptGuardRequest) -> Dict[str, Any]:
    return sec_mod.analyze_prompt_guardrails(req.prompt)


@router.post("/security/bandit")
def run_bandit_scan(req: BanditScanRequest) -> Dict[str, Any]:
    return sec_mod.run_bandit_scan(req.code, req.timeout_seconds)


@router.post("/security/sandbox")
def run_security_sandbox(req: SandboxRequest) -> Dict[str, Any]:
    return sec_mod.run_sandboxed_python(req.code, req.timeout_seconds)
