"""REST routers for Overview, IAM (M14), Model Studio (M1), Training (M2), Inference (M3), Memory (M4), and RAG (M5)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user, get_user_permissions, log_audit
from app.core.config import settings
from app.core.module_loader import load_module
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.database.models import (
    AIMemory,
    AIModel,
    APIRegistration,
    Agent,
    AgentWorkflow,
    AuditLog,
    Conversation,
    Dataset,
    DeploymentRecord,
    Document,
    EmbeddingMetadata,
    EvaluationResult,
    ModelVersion,
    MonitoringEvent,
    Permission,
    Project,
    Role,
    SecurityScan,
    ToolRegistration,
    TrainingExperiment,
    User,
    VulnerabilityReport,
)

model_studio_mod = load_module("ai-model-studio")
training_mod = load_module("training-lab")
inference_mod = load_module("inference-engine")
memory_mod = load_module("memory-engine")
rag_mod = load_module("rag-engine")
iam_mod = load_module("iam")

router = APIRouter()


# ---------- Schemas ----------
class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    email: str
    full_name: str = ""
    password: str = Field(min_length=6)
    role: str = "viewer"


class PermissionCheckRequest(BaseModel):
    permission: str


class TokenizeRequest(BaseModel):
    text: str
    d_model: int = 16


class ExperimentRequest(BaseModel):
    architecture: str
    text: str = "AstraOS unifies autonomous AI agents"
    d_model: int = 32


class ModelCreateRequest(BaseModel):
    name: str
    architecture: str
    category: str = "llm"
    provider: str = "local"
    parameters_count: str = "10M"
    context_window: int = 4096


class TrainingRunRequest(BaseModel):
    name: str = "Untitled Experiment"
    method: str = "LoRA"
    base_model: str = "astra-gpt-mini"
    dataset_name: str = "astra-instruct-sft-v1"
    epochs: int = 10
    lr: float = 0.0002
    rank: int = 8
    alpha: int = 16
    beta: float = 0.1
    temperature: float = 2.0


class SyntheticDatasetRequest(BaseModel):
    name: str = "synthetic-generated-v1"
    domain: str = "enterprise-ai"
    count: int = 5


class InferenceRequest(BaseModel):
    prompt: str
    model: str = "auto"
    use_cache: bool = True
    backend: Literal["auto", "ollama", "vllm", "transformers", "transformers-speculative"] = "auto"
    num_ctx: int = Field(default=4096, ge=256, le=131072)
    max_tokens: int = Field(default=512, ge=1, le=32768)
    draft_model: str = ""
    reasoning_mode: Literal["standard", "cot", "test-time-scaling", "rlm"] = "standard"
    num_candidates: int = Field(default=3, ge=2, le=8)
    max_subtasks: int = Field(default=4, ge=1, le=6)
    temperature: float = Field(default=0.2, ge=0, le=2)
    quantization: Literal["none", "4bit", "8bit"] = "none"
    kv_cache_impl: Literal["dynamic", "static", "offloaded"] = "dynamic"


class VisionRequest(BaseModel):
    prompt: str = Field(default="Describe this image.", min_length=1, max_length=4000)
    model: str = Field(default="llava", min_length=1, max_length=256)
    image_base64: str = Field(min_length=1, max_length=11_184_812)


class AudioTranscriptionRequest(BaseModel):
    model: str = Field(default="openai/whisper-tiny", min_length=1, max_length=512)
    audio_base64: str = Field(min_length=1, max_length=11_184_812)


class QuantRequest(BaseModel):
    params_billions: float = 7.0
    layers: int = 32
    hidden_dim: int = 4096
    seq_len: int = 4096
    batch_size: int = 1


class MemoryCreateRequest(BaseModel):
    session_id: str = "global"
    memory_type: str = "semantic"
    key: str = ""
    content: str
    importance: float = 0.6


class MemoryQueryRequest(BaseModel):
    query: str
    memory_type: Optional[str] = None
    top_k: int = 5


class PromptCompressRequest(BaseModel):
    prompt: str


class ContextAnalyzeRequest(BaseModel):
    items: List[str]
    max_window_tokens: int = 4096


class DocumentIngestRequest(BaseModel):
    title: str
    content: str
    source: str = "manual"
    chunk_size: int = 100
    overlap: int = 20


class RAGQueryRequest(BaseModel):
    query: str
    top_k: int = 4
    mode: str = "hybrid"


class RealTrainingRequest(BaseModel):
    method: str = "LoRA"
    base_model: str = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
    texts: List[str]
    output_dir: str = "data/training-output"
    epochs: int = 1
    rank: int = 8
    learning_rate: float = 0.0002


# ---------- Overview ----------
@router.get("/overview")
def platform_overview(db: Session = Depends(get_db)) -> Dict[str, Any]:
    return {
        "platform": settings.app_name,
        "version": settings.app_version,
        "zero_budget_mode": True,
        "entities_count": 22,
        "modules_count": 15,
        "counts": {
            "users": db.query(User).count(),
            "projects": db.query(Project).count(),
            "models": db.query(AIModel).count(),
            "model_versions": db.query(ModelVersion).count(),
            "training_experiments": db.query(TrainingExperiment).count(),
            "datasets": db.query(Dataset).count(),
            "documents": db.query(Document).count(),
            "embeddings": db.query(EmbeddingMetadata).count(),
            "conversations": db.query(Conversation).count(),
            "memories": db.query(AIMemory).count(),
            "agents": db.query(Agent).count(),
            "workflows": db.query(AgentWorkflow).count(),
            "tools": db.query(ToolRegistration).count(),
            "apis": db.query(APIRegistration).count(),
            "security_scans": db.query(SecurityScan).count(),
            "vulnerabilities": db.query(VulnerabilityReport).count(),
            "evaluations": db.query(EvaluationResult).count(),
            "monitoring_events": db.query(MonitoringEvent).count(),
            "deployments": db.query(DeploymentRecord).count(),
            "audit_logs": db.query(AuditLog).count(),
        },
        "services": {
            "ollama": inference_mod.check_ollama_status(settings.ollama_url),
            "qdrant": rag_mod.check_qdrant_status(settings.qdrant_url),
        },
    }


# ---------- Module 14: IAM ----------
@router.post("/iam/login")
def iam_login(req: LoginRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        log_audit(db, req.username, "iam.login", "auth", outcome="failed")
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    role_name = user.role.name if user.role else "viewer"
    perms = get_user_permissions(db, user.role_id)
    token_data = create_access_token(user.username, role=role_name, permissions=perms)
    log_audit(db, user.username, "iam.login", "auth", outcome="success", details={"role": role_name})
    return {
        **token_data,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": role_name,
            "permissions": perms,
        },
    }


@router.post("/iam/register")
def iam_register(req: RegisterRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if db.query(User).filter((User.username == req.username) | (User.email == req.email)).first():
        raise HTTPException(status_code=409, detail="Username or email already exists")
    role = db.query(Role).filter(Role.name == req.role).first() or db.query(Role).filter(Role.name == "viewer").first()
    user = User(
        username=req.username,
        email=req.email,
        full_name=req.full_name or req.username,
        password_hash=hash_password(req.password),
        role_id=role.id if role else None,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_audit(db, user.username, "iam.register", f"user:{user.username}")
    return {"id": user.id, "username": user.username, "email": user.email, "role": role.name if role else "viewer"}


@router.get("/iam/me")
def iam_me(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return user


@router.get("/iam/users")
def iam_list_users(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.name if u.role else "viewer",
            "is_active": u.is_active,
            "auth_provider": u.auth_provider,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.get("/iam/roles")
def iam_list_roles(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    roles = db.query(Role).all()
    out = []
    for r in roles:
        perms = [p.code for p in db.query(Permission).filter(Permission.role_id == r.id).all()]
        out.append({"id": r.id, "name": r.name, "description": r.description, "permissions": perms})
    return out


@router.post("/iam/check-permission")
def iam_check_perm(req: PermissionCheckRequest, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return iam_mod.check_permission(user.get("permissions", []), req.permission)


@router.get("/iam/oidc-discovery")
def iam_oidc_discovery(request: Request) -> Dict[str, Any]:
    return iam_mod.build_oidc_discovery(str(request.base_url))


@router.get("/iam/keycloak-realm")
def iam_keycloak_realm() -> Dict[str, Any]:
    return iam_mod.export_keycloak_realm(settings.keycloak_realm, settings.keycloak_client_id)


@router.get("/iam/audit-logs")
def iam_audit_logs(limit: int = 40, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "actor": l.actor,
            "action": l.action,
            "resource": l.resource,
            "outcome": l.outcome,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


# ---------- Module 1: AI Model Studio ----------
@router.get("/models")
def list_models(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    models = db.query(AIModel).order_by(AIModel.created_at.asc()).all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "architecture": m.architecture,
            "category": m.category,
            "provider": m.provider,
            "parameters_count": m.parameters_count,
            "context_window": m.context_window,
            "status": m.status,
            "versions_count": len(m.versions),
        }
        for m in models
    ]


@router.post("/models")
def register_model(req: ModelCreateRequest, db: Session = Depends(get_db), user: Optional[Dict[str, Any]] = Depends(get_optional_user)) -> Dict[str, Any]:
    if db.query(AIModel).filter(AIModel.name == req.name).first():
        raise HTTPException(status_code=409, detail="Model with that name already exists")
    m = AIModel(**req.model_dump(), status="ready")
    db.add(m)
    db.flush()
    db.add(ModelVersion(model_id=m.id, version="1.0.0", quantization="fp16", metrics={"created_by": user["username"] if user else "local"}))
    db.commit()
    return {"id": m.id, "name": m.name, "architecture": m.architecture}


@router.get("/models/experiments/catalog")
def model_experiments_catalog() -> List[Dict[str, str]]:
    return model_studio_mod.list_supported_experiments()


@router.get("/models/runtimes")
def model_runtimes() -> Dict[str, Any]:
    return model_studio_mod.get_runtime_integrations()


@router.post("/models/tokenize")
def model_tokenize(req: TokenizeRequest) -> Dict[str, Any]:
    return model_studio_mod.tokenize_and_embed(req.text, d_model=req.d_model)


@router.post("/models/experiments/run")
def model_run_experiment(req: ExperimentRequest) -> Dict[str, Any]:
    try:
        return model_studio_mod.run_architecture_experiment(req.architecture, req.text, d_model=req.d_model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------- Module 2: Training & Fine-Tuning Lab ----------
@router.get("/training/experiments")
def list_training_experiments(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    exps = db.query(TrainingExperiment).order_by(TrainingExperiment.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "name": e.name,
            "method": e.method,
            "base_model": e.base_model,
            "dataset_name": e.dataset_name,
            "hyperparameters": e.hyperparameters,
            "metrics": e.metrics,
            "loss_curve": e.loss_curve,
            "status": e.status,
            "created_at": e.created_at.isoformat(),
        }
        for e in exps
    ]


@router.post("/training/run")
def run_training(req: TrainingRunRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    res = training_mod.run_training_experiment(
        method=req.method,
        base_model=req.base_model,
        epochs=req.epochs,
        lr=req.lr,
        rank=req.rank,
        alpha=req.alpha,
        beta=req.beta,
        temperature=req.temperature,
    )
    exp = TrainingExperiment(
        name=req.name,
        method=res["method"],
        base_model=req.base_model,
        dataset_name=req.dataset_name,
        hyperparameters=res["hyperparameters"],
        metrics=res["metrics"],
        loss_curve=res["loss_curve"],
        status="completed",
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return {**res, "id": exp.id, "name": exp.name}


@router.get("/training/datasets")
def list_datasets(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    ds = db.query(Dataset).order_by(Dataset.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "domain": d.domain,
            "format": d.format,
            "sample_count": d.sample_count,
            "description": d.description,
            "samples_preview": d.samples_preview,
        }
        for d in ds
    ]


@router.post("/training/datasets/generate")
def generate_dataset(req: SyntheticDatasetRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    samples = training_mod.generate_synthetic_dataset(req.domain, req.count)
    existing = db.query(Dataset).filter(Dataset.name == req.name).first()
    if existing:
        existing.sample_count = len(samples)
        existing.samples_preview = samples
        db.commit()
        return {"id": existing.id, "name": existing.name, "samples": samples}
    ds = Dataset(
        name=req.name,
        domain=req.domain,
        format="jsonl",
        sample_count=len(samples),
        description=f"Synthetic {req.domain} dataset generated by AstraOS Training Lab.",
        samples_preview=samples,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return {"id": ds.id, "name": ds.name, "samples": samples}


@router.post("/training/run-real")
def run_real_training(req: RealTrainingRequest) -> Dict[str, Any]:
    if not req.texts:
        raise HTTPException(status_code=400, detail="At least one training text is required")
    from pathlib import Path
    output_dir = str(settings.base_dir / req.output_dir)
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    return training_mod.run_real_training(
        method=req.method,
        model_name=req.base_model,
        train_texts=req.texts,
        output_dir=output_dir,
        epochs=req.epochs,
        rank=req.rank,
        learning_rate=req.learning_rate,
    )


# ---------- Module 3: Inference Engine ----------
@router.get("/inference/status")
def inference_status() -> Dict[str, Any]:
    return {
        "ollama": inference_mod.check_ollama_status(settings.ollama_url),
        "vllm": inference_mod.check_vllm_status(settings.vllm_url),
        "cache": inference_mod.CACHE.stats(),
    }


@router.post("/inference/generate")
def inference_generate(req: InferenceRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if req.backend == "transformers-speculative" and (
        not req.draft_model.strip() or req.model == "auto"
    ):
        raise HTTPException(
            status_code=422,
            detail="Speculative decoding requires explicit local target and draft model IDs.",
        )
    try:
        result = inference_mod.run_inference(
            prompt=req.prompt,
            model=req.model,
            use_cache=req.use_cache,
            ollama_url=settings.ollama_url,
            backend=req.backend,
            vllm_url=settings.vllm_url,
            num_ctx=req.num_ctx,
            max_tokens=req.max_tokens,
            draft_model=req.draft_model,
            reasoning_mode=req.reasoning_mode,
            num_candidates=req.num_candidates,
            max_subtasks=req.max_subtasks,
            temperature=req.temperature,
            quantization=req.quantization,
            kv_cache_impl=req.kv_cache_impl,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    conv = Conversation(
        title=req.prompt[:60],
        model_used=result["model"],
        messages=[
            {"role": "user", "content": req.prompt},
            {"role": "assistant", "content": result["response"]},
        ],
        total_tokens=result["tokens_in"] + result["tokens_out"],
    )
    db.add(conv)
    db.commit()
    return result


@router.post("/inference/vision")
def inference_vision(req: VisionRequest) -> Dict[str, Any]:
    try:
        return inference_mod.run_ollama_vision(
            prompt=req.prompt,
            image_base64=req.image_base64,
            model=req.model,
            ollama_url=settings.ollama_url,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/inference/transcribe")
def inference_transcribe(req: AudioTranscriptionRequest) -> Dict[str, Any]:
    try:
        return inference_mod.transcribe_local_audio(
            audio_base64=req.audio_base64,
            model=req.model,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/inference/quantization-estimate")
def inference_quant(req: QuantRequest) -> Dict[str, Any]:
    return inference_mod.estimate_quantization_and_kv(
        params_billions=req.params_billions,
        layers=req.layers,
        hidden_dim=req.hidden_dim,
        seq_len=req.seq_len,
        batch_size=req.batch_size,
    )


# ---------- Module 4: Context Engineering & AI Memory ----------
@router.get("/memory")
def list_memories(memory_type: Optional[str] = None, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    q = db.query(AIMemory)
    if memory_type:
        q = q.filter(AIMemory.memory_type == memory_type)
    items = q.order_by(AIMemory.importance.desc(), AIMemory.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "session_id": m.session_id,
            "memory_type": m.memory_type,
            "key": m.key,
            "content": m.content,
            "importance": m.importance,
            "access_count": m.access_count,
            "created_at": m.created_at.isoformat(),
        }
        for m in items
    ]


@router.post("/memory")
def create_memory(req: MemoryCreateRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    m = AIMemory(**req.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "memory_type": m.memory_type, "key": m.key, "content": m.content, "importance": m.importance}


@router.post("/memory/recall")
def recall_memories(req: MemoryQueryRequest, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    q = db.query(AIMemory)
    if req.memory_type:
        q = q.filter(AIMemory.memory_type == req.memory_type)
    rows = q.all()
    payload = [{"id": r.id, "memory_type": r.memory_type, "key": r.key, "content": r.content, "importance": r.importance} for r in rows]
    return memory_mod.score_memories(req.query, payload, top_k=req.top_k)


@router.post("/memory/compress")
def compress_prompt(req: PromptCompressRequest) -> Dict[str, Any]:
    return memory_mod.compress_prompt(req.prompt)


@router.post("/memory/context-analyze")
def analyze_context(req: ContextAnalyzeRequest) -> Dict[str, Any]:
    return memory_mod.analyze_context_window(req.items, max_window_tokens=req.max_window_tokens)


# ---------- Module 5: Enterprise RAG ----------
@router.get("/rag/documents")
def list_rag_documents(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "title": d.title,
            "source": d.source,
            "content_type": d.content_type,
            "chunk_count": d.chunk_count,
            "preview": d.content[:220],
            "created_at": d.created_at.isoformat(),
        }
        for d in docs
    ]


@router.post("/rag/documents")
def ingest_document(req: DocumentIngestRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    chunks = rag_mod.chunk_text(req.content, chunk_size=req.chunk_size, overlap=req.overlap)
    doc = Document(
        title=req.title,
        source=req.source,
        content_type="text/plain",
        content=req.content,
        chunk_count=len(chunks),
    )
    db.add(doc)
    db.flush()
    for idx, ch in enumerate(chunks):
        db.add(
            EmbeddingMetadata(
                document_id=doc.id,
                chunk_index=idx,
                chunk_text=ch,
                embedding_model="astra-tfidf-hybrid-v1",
                vector_dim=256,
                vector_store="local-hybrid",
                token_estimate=len(ch.split()),
            )
        )
    db.commit()
    rag_mod.qdrant_index_chunks(
        settings.qdrant_url,
        "astraos_documents",
        [{"chunk_text": ch, "document_id": doc.id, "title": req.title, "source": req.source} for ch in chunks],
    )
    return {"id": doc.id, "title": doc.title, "chunk_count": len(chunks)}


from importlib.util import find_spec

_HAS_MULTIPART = find_spec("python_multipart") is not None or find_spec("multipart") is not None


def _save_rag_doc(db: Session, title: str, source: str, content_type: str, text: str) -> Dict[str, Any]:
    chunks = rag_mod.chunk_text(text, chunk_size=120, overlap=25)
    doc = Document(
        title=title,
        source=source,
        content_type=content_type,
        content=text,
        chunk_count=len(chunks),
    )
    db.add(doc)
    db.flush()
    for idx, ch in enumerate(chunks):
        db.add(
            EmbeddingMetadata(
                document_id=doc.id,
                chunk_index=idx,
                chunk_text=ch,
                embedding_model="astra-tfidf-hybrid-v1",
                vector_dim=256,
                vector_store="local-hybrid",
                token_estimate=len(ch.split()),
            )
        )
    db.commit()
    return {"id": doc.id, "title": doc.title, "chunk_count": len(chunks)}


@router.post("/rag/upload")
async def upload_document(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Accepts JSON ({title, content, filename}), raw UTF-8 text, or multipart when python-multipart is installed."""
    ct = request.headers.get("content-type", "")
    if "application/json" in ct:
        payload = await request.json()
        text = str(payload.get("content", "")).strip()
        title = str(payload.get("title") or payload.get("filename") or "Uploaded Document")
        source = str(payload.get("filename") or "upload")
        if not text:
            raise HTTPException(status_code=400, detail="Document content cannot be empty.")
        return _save_rag_doc(db, title, source, "text/plain", text)

    if _HAS_MULTIPART and "multipart/form-data" in ct:
        form = await request.form()
        file_obj = form.get("file")
        raw = await file_obj.read() if hasattr(file_obj, "read") else b""
        text = raw.decode("utf-8", errors="ignore").strip()
        if not text:
            raise HTTPException(status_code=400, detail="Uploaded file contained no readable UTF-8 text.")
        fname = getattr(file_obj, "filename", "upload") or "upload"
        title = str(form.get("title") or fname)
        return _save_rag_doc(db, title, fname, getattr(file_obj, "content_type", "text/plain") or "text/plain", text)

    raw = await request.body()
    text = raw.decode("utf-8", errors="ignore").strip()
    if not text:
        raise HTTPException(status_code=400, detail="No readable UTF-8 content provided. Send JSON {title, content} or raw text.")
    return _save_rag_doc(db, "Uploaded Document", "raw-upload", ct or "text/plain", text)


@router.post("/rag/query")
def query_rag(req: RAGQueryRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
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
    result = rag_mod.hybrid_search(req.query, chunks, top_k=max(req.top_k * 2, 8), mode=req.mode)
    qdrant = rag_mod.qdrant_search_chunks(
        settings.qdrant_url,
        "astraos_documents",
        req.query,
        top_k=req.top_k,
    )
    result["qdrant"] = qdrant
    reranked = rag_mod.rerank_chunks(req.query, result["results"], top_k=req.top_k)
    result["results"] = reranked
    return result


@router.get("/rag/graph")
def rag_knowledge_graph(db: Session = Depends(get_db)) -> Dict[str, Any]:
    docs = [{"title": d.title, "content": d.content} for d in db.query(Document).all()]
    return rag_mod.extract_knowledge_graph(docs)


@router.get("/rag/embeddings/compare")
def rag_embeddings_compare() -> List[Dict[str, Any]]:
    return rag_mod.compare_embedding_models()
