"""Initial seed data for AstraOS (idempotent)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.models import (
    AIMemory,
    AIModel,
    APIRegistration,
    Agent,
    AuditLog,
    Dataset,
    DeploymentRecord,
    Document,
    EmbeddingMetadata,
    EvaluationResult,
    ModelVersion,
    Permission,
    Project,
    Role,
    ToolRegistration,
    TrainingExperiment,
    User,
)


ROLE_PERMISSIONS = {
    "admin": [
        "platform:admin",
        "models:read", "models:write",
        "training:run",
        "rag:read", "rag:write",
        "agents:run", "agents:approve",
        "security:scan",
        "apis:manage",
        "cloud:deploy",
        "iam:manage",
        "observability:read",
        "evaluation:run",
    ],
    "developer": [
        "models:read", "models:write",
        "training:run",
        "rag:read", "rag:write",
        "agents:run",
        "security:scan",
        "apis:manage",
        "observability:read",
        "evaluation:run",
    ],
    "viewer": [
        "models:read",
        "rag:read",
        "observability:read",
    ],
}


SEED_MODELS = [
    ("astra-gpt-mini", "GPT Decoder-Only Transformer", "llm", "local-numpy", "12M (demo)", 4096),
    ("astra-bert-encoder", "BERT Bidirectional Encoder", "nlp", "local-numpy", "8M (demo)", 512),
    ("astra-vit-patch16", "Vision Transformer (ViT)", "vision", "local-numpy", "6M (demo)", 196),
    ("astra-moe-4x", "Mixture of Experts (Top-2)", "llm", "local-numpy", "18M (demo)", 8192),
    ("astra-mamba-ssm", "Mamba Selective SSM", "ssm", "local-numpy", "10M (demo)", 16384),
    ("astra-diffusion-ddpm", "DDPM Diffusion Lab", "generative", "local-numpy", "4M (demo)", 256),
    ("astra-vae-latent", "Variational Autoencoder (VAE)", "generative", "local-numpy", "2M (demo)", 128),
    ("astra-gan-dc", "DCGAN Adversarial Lab", "generative", "local-numpy", "3M (demo)", 128),
    ("astra-jepa-world", "JEPA / World Model Prototype", "world-model", "local-numpy", "5M (demo)", 512),
    ("llama3.2:3b", "Llama 3.2 (Ollama Adapter)", "llm", "ollama", "3B", 8192),
]

SEED_AGENTS = [
    ("Research Agent", "research", "Searches the Enterprise RAG knowledge base and synthesizes cited answers.", ["rag_search", "memory_recall", "graph_query"], False),
    ("Coding Agent", "coding", "Drafts modular Python/TypeScript code scaffolds and architecture diffs.", ["code_template", "ast_check"], True),
    ("Data Analysis Agent", "data_analysis", "Computes descriptive statistics, correlations, and trend summaries.", ["stats_compute", "dataset_summary"], False),
    ("Security Agent", "security", "Scans code and prompts for OWASP Top 10 and prompt injection risks.", ["security_scan", "prompt_guard"], False),
    ("Testing Agent", "testing", "Generates unit test assertions and verifies response reliability metrics.", ["rag_eval", "contract_check"], False),
    ("Documentation Agent", "documentation", "Produces API docs, ADRs, and concise technical runbooks.", ["doc_draft", "openapi_summary"], False),
    ("Planning Agent", "planning", "Decomposes complex goals into phased execution graphs with milestones.", ["plan_decompose", "risk_matrix"], False),
    ("Supervisor Agent", "supervisor", "Coordinates multi-agent handoffs, enforces HITL gates, and aggregates outputs.", ["a2a_dispatch", "hitl_gate", "checkpoint_save"], True),
]

SEED_TOOLS = [
    ("rag_search", "mcp", "Run hybrid BM25 + vector search over AstraOS RAG documents.", {"query": "string", "top_k": "integer"}, False),
    ("security_scan", "mcp", "Scan code snippet or authorized demo target for OWASP vulnerabilities.", {"code": "string", "target": "string"}, False),
    ("prompt_guard", "mcp", "Detect prompt injection, jailbreak patterns, and PII leakage.", {"prompt": "string"}, False),
    ("memory_recall", "mcp", "Query short-term, long-term, episodic, or semantic AI memory.", {"query": "string", "memory_type": "string"}, False),
    ("stats_compute", "mcp", "Compute mean, median, std, min, max, and quartiles on numeric series.", {"values": "array"}, False),
    ("deploy_manifest", "a2a", "Generate or apply a local Docker/Kubernetes deployment manifest.", {"service": "string", "replicas": "integer"}, True),
    ("approve_code_patch", "a2a", "Human-approved patch promotion gate for untrusted AI-generated code.", {"patch_id": "string"}, True),
]

SEED_DOCUMENTS = [
    (
        "AstraOS Architecture Overview",
        "docs/ARCHITECTURE.md",
        (
            "AstraOS is a modular Autonomous Enterprise AI Operating System built with FastAPI, SQLAlchemy, "
            "React, TypeScript, and open-source AI engines. It integrates 15 modules: AI Model Studio, "
            "Model Training Lab (SFT, LoRA, QLoRA, DPO, GRPO, RLHF, RLVR), Advanced Inference Engine, "
            "Context Engineering and AI Memory Engine, Enterprise RAG with hybrid BM25 and vector search plus "
            "GraphRAG, Multi-Agent Studio with 8 specialized agents, LangGraph/MCP/A2A harness engineering, "
            "API Management (REST, GraphQL, gRPC), Cloud Lab (Docker, Kubernetes, Minikube, AWS/Azure/GCP adapters), "
            "Distributed Systems, Observability (OpenTelemetry, Prometheus, Grafana, Langfuse), Evaluation (RAGAS, "
            "LLM-as-a-Judge), Cybersecurity (OWASP Top 10, SQLi, XSS, prompt injection), and IAM (OAuth2, OIDC, JWT, RBAC, Keycloak)."
        ),
    ),
    (
        "RAG & Hybrid Retrieval Best Practices",
        "docs/rag-guide.md",
        (
            "Hybrid retrieval combines lexical matching (BM25) with dense or TF-IDF cosine vector similarity "
            "using Reciprocal Rank Fusion (RRF). Reranking then boosts chunks with high query term coverage and "
            "semantic alignment. GraphRAG extracts named entities and co-occurrence relationships into a knowledge "
            "graph so multi-hop questions across modules can be answered with traceable source citations."
        ),
    ),
    (
        "Zero-Budget AI Security Guidelines",
        "docs/security-policy.md",
        (
            "All AI-generated code is treated as untrusted and must pass static vulnerability scanning before execution. "
            "AstraOS enforces parameterized SQL queries, output escaping to prevent XSS, PBKDF2-SHA256 password hashing, "
            "HS256 JWT validation with explicit algorithm allow-listing, role-based access control (RBAC), prompt injection "
            "guardrails, and human-in-the-loop (HITL) approval for sensitive agent actions such as code promotion or deployment."
        ),
    ),
]


def seed_database(db: Session) -> None:
    """Populate default roles, users, models, agents, tools, docs, datasets, APIs, and deployments."""
    # 1. Roles & Permissions
    role_map: dict[str, Role] = {}
    for role_name, perm_codes in ROLE_PERMISSIONS.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=f"AstraOS {role_name.title()} Role")
            db.add(role)
            db.flush()
            for code in perm_codes:
                db.add(Permission(role_id=role.id, code=code, description=f"Allows {code}"))
        role_map[role_name] = role

    # 2. Default Users
    default_users = [
        ("admin", "admin@astraos.local", "AstraOS Administrator", "AstraAdmin@2026!", "admin"),
        ("developer", "dev@astraos.local", "Lead AI Engineer", "AstraDev@2026!", "developer"),
        ("viewer", "viewer@astraos.local", "Security Observer", "AstraView@2026!", "viewer"),
    ]
    admin_user = None
    for username, email, full_name, pwd, rname in default_users:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            user = User(
                username=username,
                email=email,
                full_name=full_name,
                password_hash=hash_password(pwd),
                role_id=role_map[rname].id,
                is_active=True,
            )
            db.add(user)
            db.flush()
        if username == "admin":
            admin_user = user

    # 3. Default Project
    if db.query(Project).count() == 0:
        db.add(
            Project(
                name="AstraOS Core Platform",
                description="Unified zero-budget enterprise AI operating system encompassing all 15 synopsis modules.",
                owner_id=admin_user.id if admin_user else None,
                status="active",
                tags=["genai", "rag", "multi-agent", "security", "cloud"],
            )
        )

    # 4. AI Models & Versions
    if db.query(AIModel).count() == 0:
        for name, arch, cat, provider, params, ctx in SEED_MODELS:
            model = AIModel(
                name=name,
                architecture=arch,
                category=cat,
                provider=provider,
                parameters_count=params,
                context_window=ctx,
                status="ready" if provider != "ollama" else "adapter_standby",
                config={"zero_budget": True, "runtime": provider},
            )
            db.add(model)
            db.flush()
            db.add(
                ModelVersion(
                    model_id=model.id,
                    version="1.0.0",
                    quantization="fp16" if provider == "local-numpy" else "q4_k_m",
                    metrics={"latency_ms": 12.4, "perplexity": 14.2},
                    artifact_path=f"models/{name}/v1.0.0",
                )
            )

    # 5. Datasets
    if db.query(Dataset).count() == 0:
        db.add_all([
            Dataset(
                name="astra-instruct-sft-v1",
                domain="enterprise-ai",
                format="jsonl",
                sample_count=120,
                description="Curated zero-budget instruction tuning examples for AstraOS assistant workflows.",
                samples_preview=[
                    {"instruction": "Explain LoRA in two sentences.", "response": "LoRA freezes base weights and trains low-rank update matrices A and B, drastically reducing memory overhead."}
                ],
            ),
            Dataset(
                name="astra-dpo-preferences-v1",
                domain="alignment",
                format="jsonl",
                sample_count=80,
                description="Chosen vs rejected preference pairs for DPO and reward modeling labs.",
                samples_preview=[
                    {"prompt": "How to prevent SQL injection?", "chosen": "Use parameterized queries.", "rejected": "Concatenate user input directly into SQL strings."}
                ],
            ),
        ])

    # 6. Training Experiments
    if db.query(TrainingExperiment).count() == 0:
        db.add(
            TrainingExperiment(
                name="Baseline SFT + LoRA Run",
                method="LoRA",
                base_model="astra-gpt-mini",
                dataset_name="astra-instruct-sft-v1",
                hyperparameters={"rank": 8, "alpha": 16, "lr": 0.0002, "epochs": 3},
                metrics={"final_loss": 0.614, "trainable_params_pct": 1.84, "reward_gain": 0.31},
                loss_curve=[{"step": i + 1, "loss": round(2.1 * (0.78 ** i) + 0.18, 4)} for i in range(10)],
                status="completed",
            )
        )

    # 7. Documents & Embeddings Metadata
    if db.query(Document).count() == 0:
        for title, source, content in SEED_DOCUMENTS:
            doc = Document(
                title=title,
                source=source,
                content_type="text/markdown",
                content=content,
                chunk_count=1,
                metadata_json={"seeded": True},
            )
            db.add(doc)
            db.flush()
            db.add(
                EmbeddingMetadata(
                    document_id=doc.id,
                    chunk_index=0,
                    chunk_text=content,
                    embedding_model="astra-tfidf-hybrid-v1",
                    vector_dim=256,
                    vector_store="local-hybrid",
                    token_estimate=len(content.split()),
                )
            )

    # 8. AI Memories
    if db.query(AIMemory).count() == 0:
        db.add_all([
            AIMemory(session_id="global", memory_type="semantic", key="zero_budget_rule", content="AstraOS prioritizes free, open-source, locally hosted technologies with zero paid cloud dependencies.", importance=0.95),
            AIMemory(session_id="global", memory_type="long_term", key="security_posture", content="Always run static vulnerability scans and enforce human approval for AI-generated code patches.", importance=0.9),
            AIMemory(session_id="global", memory_type="episodic", key="bootstrap_event", content="AstraOS platform initialized with 15 enterprise modules and 22 relational database entities.", importance=0.7),
        ])

    # 9. Agents (all 8 from Synopsis Module 6)
    if db.query(Agent).count() == 0:
        for name, role_type, desc, tools, hitl in SEED_AGENTS:
            db.add(
                Agent(
                    name=name,
                    role_type=role_type,
                    description=desc,
                    system_prompt=f"You are the AstraOS {name}. Focus on accurate, verifiable, zero-budget enterprise engineering.",
                    framework="langgraph",
                    tools=tools,
                    requires_hitl=hitl,
                    status="idle",
                )
            )

    # 10. Tools (MCP & A2A)
    if db.query(ToolRegistration).count() == 0:
        for name, proto, desc, schema, approval in SEED_TOOLS:
            db.add(
                ToolRegistration(
                    name=name,
                    protocol=proto,
                    description=desc,
                    input_schema=schema,
                    requires_approval=approval,
                )
            )

    # 11. API Registrations
    if db.query(APIRegistration).count() == 0:
        apis = [
            ("Model Studio API", "/api/v1/models", "GET", "REST", "v1", "JWT", 120, "Kong Adapter"),
            ("Training Lab API", "/api/v1/training/run", "POST", "REST", "v1", "JWT", 60, "WSO2 Adapter"),
            ("Enterprise RAG Query", "/api/v1/rag/query", "POST", "REST", "v1", "JWT", 180, "Apigee Adapter"),
            ("Agent Orchestration", "/api/v1/agents/orchestrate", "POST", "REST", "v1", "OAuth2+JWT", 60, "MuleSoft Adapter"),
            ("Unified GraphQL Gateway", "/graphql", "POST", "GraphQL", "v1", "JWT", 120, "AstraOS Gateway"),
            ("Inference gRPC Contract", "/proto/astraos_inference.proto", "RPC", "gRPC", "v1", "mTLS/JWT", 240, "AstraOS Gateway"),
            ("Security Scanner API", "/api/v1/security/scan", "POST", "REST", "v1", "JWT", 90, "Okta Adapter"),
            ("Prometheus Metrics", "/metrics", "GET", "REST", "v1", "Internal", 300, "AstraOS Gateway"),
        ]
        for name, path, method, proto, ver, auth, rpm, gw in apis:
            db.add(
                APIRegistration(
                    name=name, path=path, method=method, protocol=proto,
                    version=ver, auth_mode=auth, rate_limit_rpm=rpm, gateway_adapter=gw,
                )
            )

    # 12. Deployment Records
    if db.query(DeploymentRecord).count() == 0:
        db.add_all([
            DeploymentRecord(service_name="astraos-backend", environment="local-docker", target_platform="docker-compose", image_tag="astraos/backend:1.0.0", replicas=1, status="running"),
            DeploymentRecord(service_name="astraos-frontend", environment="local-docker", target_platform="docker-compose", image_tag="astraos/frontend:1.0.0", replicas=1, status="running"),
            DeploymentRecord(service_name="qdrant-vector-db", environment="local-k8s", target_platform="kubernetes-minikube", image_tag="qdrant/qdrant:latest", replicas=1, status="ready_manifest"),
            DeploymentRecord(service_name="keycloak-iam", environment="local-k8s", target_platform="kubernetes-minikube", image_tag="quay.io/keycloak/keycloak:latest", replicas=1, status="ready_manifest"),
        ])

    # 13. Initial Evaluation Result
    if db.query(EvaluationResult).count() == 0:
        db.add(
            EvaluationResult(
                suite_name="Baseline RAGAS Suite",
                eval_type="ragas",
                target_name="AstraOS Hybrid RAG",
                scores={"faithfulness": 0.91, "answer_relevancy": 0.88, "context_precision": 0.86, "hallucination_risk": 0.09},
                overall_score=0.883,
                details={"samples_evaluated": 3, "note": "Seeded baseline evaluation."},
            )
        )

    # 14. Bootstrap Audit Log
    if db.query(AuditLog).count() == 0:
        db.add(
            AuditLog(
                actor="system",
                action="platform.bootstrap",
                resource="astraos",
                outcome="success",
                details={"entities_initialized": 22, "modules": 15},
            )
        )

    db.commit()
