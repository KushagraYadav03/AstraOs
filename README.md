# AstraOS — Autonomous Enterprise AI Operating System

AstraOS is a modular, open-source, enterprise AI engineering platform that brings model experimentation, training, local inference, retrieval-augmented generation, agent orchestration, API management, cloud deployment tools, observability, evaluation, cybersecurity, and identity management into one unified control plane. The system is implemented as a React/TypeScript dashboard backed by a FastAPI service, with SQLite for zero-config local operation and optional PostgreSQL, Qdrant, Redis, Keycloak, Prometheus, Grafana, Docker, Kubernetes, n8n, and local AI runtimes for an enterprise deployment stack.

The project addresses the fragmentation of modern AI engineering tools by providing a single workspace for the complete lifecycle of AI applications. AstraOS supports 15 functional modules and persists the platform through 22 SQLAlchemy database entities. It is designed primarily for local and self-hosted use: hosted AI APIs and paid model services are not required, and cloud deployment features generate configuration or simulate infrastructure behavior rather than making real cloud deployment calls.

## Project Objectives

- Unify AI/ML experimentation and enterprise AI operations in one dashboard.
- Provide local model architecture demonstrations and training/fine-tuning workflows.
- Support private inference through loopback-only Ollama and vLLM, plus cached Transformers models.
- Enable document ingestion, hybrid search, reranking, GraphRAG, and cited retrieval answers.
- Orchestrate specialized AI agents using LangGraph, MCP, A2A, checkpoints, and human approval gates.
- Provide REST, GraphQL, gRPC, event queue, and enterprise gateway adapter interfaces.
- Support Docker and Kubernetes configuration generation, load-balancing simulation, and offline cloud configuration generation.
- Centralize request monitoring, Prometheus metrics, Grafana dashboards, RAG evaluation, and LLM judging.
- Include static OWASP-oriented security checks, prompt guardrails, vulnerability reporting, and a Bandit integration.
- Implement JWT authentication, PBKDF2-SHA256 password hashing, role-based access control, audit logs, OIDC discovery, and Keycloak configuration export.

## Implemented Capabilities

| Area | Implemented features |
|---|---|
| AI Model Studio | Model catalog, tokenization, scaled dot-product attention, ML benchmarks, GPT, BERT, ViT, MoE, Mamba SSM, diffusion, VAE, GAN, and JEPA demonstrations |
| Training & Fine-Tuning | SFT, LoRA, QLoRA, DPO, GRPO, RLHF/RLVR-style runs, reward modeling, knowledge distillation, synthetic datasets, and experiment tracking |
| Inference | Ollama, vLLM, Transformers, speculative decoding, 4-bit/8-bit modes, KV-cache strategies, routing, semantic cache, standard/CoT/test-time-scaling/RLM-style modes, vision Q&A, and PCM WAV transcription |
| Memory & RAG | Short-, long-, episodic-, and semantic memory; prompt compression; context analysis and compaction; document upload/chunking; BM25 and TF-IDF hybrid RRF search; reranking; GraphRAG; citations |
| Agentic AI | Eight specialized roles, supervisor orchestration, LangGraph `StateGraph`, MCP JSON-RPC tools, A2A cards and envelopes, checkpoints, tool registration, and HITL approval workflows |
| API & Integration | REST API registry, GraphQL gateway, gRPC `.proto` contract and server support, asynchronous event queue, and Kong, WSO2, MuleSoft, Apigee, Okta, and cloud adapter profiles |
| Cloud & Distributed Systems | Docker Compose, Kubernetes/Minikube manifests, offline Azure/Cloud Run/ECS/Lambda configuration generation, round-robin load balancing, and circuit-breaker simulation |
| Operations & Reliability | OpenTelemetry-style spans, trace IDs, HTTP metrics, CPU/RAM monitoring, Prometheus output, Grafana provisioning, RAGAS-style metrics, and LLM-as-a-Judge |
| Security & IAM | OWASP Top 10 code scanning, SQLi/XSS/prompt-injection checks, prompt guardrails, Bandit support, JWT, RBAC, permissions, OIDC discovery, Keycloak export, and audit logs |
| User Interface | React + TypeScript enterprise dashboard with module navigation, live entity counts, runtime status, interactive experiments, workflow approvals, and dark-mode styling |

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, TypeScript, Vite, Lucide React |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| AI/ML | NumPy, Scikit-learn, PyTorch, Transformers, Diffusers, PEFT, TRL, TensorFlow, Sentence Transformers |
| Retrieval & Memory | BM25/TF-IDF hybrid RRF, in-memory local retrieval, optional Qdrant |
| Agent Frameworks | LangGraph, LangChain Core, MCP-style JSON-RPC, A2A-style envelopes |
| Data & Integration | SQLite, optional PostgreSQL, Redis, GraphQL-style gateway, gRPC |
| Security & Observability | PBKDF2-SHA256, HS256 JWT, OpenTelemetry-style tracing, Prometheus, Grafana, Bandit |
| Infrastructure | Docker, Docker Compose, Kubernetes/Minikube, Nginx, n8n, optional Keycloak |
| Testing | Pytest, FastAPI TestClient, frontend TypeScript/Vite build |

## Quick Start (Zero-Budget Local Mode)

### 1. Backend (FastAPI + SQLAlchemy + 14 AI/Ops Engines)
```powershell
cd c:\Users\kusha\AstraOS\backend
uvicorn app.main:app --reload --port 8000
```
- Swagger API Docs: http://127.0.0.1:8000/docs
- GraphQL Gateway: http://127.0.0.1:8000/graphql
- Prometheus Metrics: http://127.0.0.1:8000/metrics
- Default SQLite database auto-initializes at `data/astraos.db` with all 22 entities seeded.

### 2. Frontend (Module 15 — React + Vite + TypeScript Dashboard)
```powershell
cd c:\Users\kusha\AstraOS\frontend
npm install
npm run dev
```
- Dashboard URL: http://localhost:5173

### 3. One-Command Windows Launcher
```powershell
.\start.ps1
```

### Default Local Dev Accounts (Rotate Before Shared Deployment)
| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `AstraAdmin@2026!` |
| Developer | `developer` | `AstraDev@2026!` |
| Viewer | `viewer` | `AstraView@2026!` |

## Implemented Modules (15/15)
1. **AI Model Studio** (`ai-model-studio/`) — ML benchmarks, Tokenizer, Attention, GPT, BERT, ViT, MoE, Mamba SSM, Diffusion, VAE, GAN, JEPA
2. **Model Training & Fine-Tuning Lab** (`training-lab/`) — SFT, LoRA, QLoRA, DPO, GRPO, RLHF/RLVR, Knowledge Distillation, Synthetic Data
3. **Advanced Inference Engine** (`inference-engine/`) — Loopback-only Ollama/vLLM, local CoT/test-time scaling/RLM-style modes, Transformers inference/speculative decoding and optional 4/8-bit quantization, KV-cache strategies, routing, semantic cache, Ollama vision image Q&A, and local Whisper WAV transcription
4. **Context Engineering & AI Memory** (`memory-engine/`) — Prompt compression, context rot diagnostics, compaction, Short/Long/Episodic/Semantic memory
5. **Enterprise RAG Engine** (`rag-engine/`) — Document ingestion/upload, chunking, BM25 + TF-IDF cosine hybrid RRF search, reranking, GraphRAG entity graph, cited Q&A
6. **Agentic AI & Multi-Agent Studio** (`agent-studio/`) — 8 specialized agents (Research, Coding, Data Analysis, Security, Testing, Documentation, Planning, Supervisor), HITL approval gates
7. **Agent Frameworks & Harness** (`agent-studio/`) — Real LangGraph `StateGraph`, MCP JSON-RPC 2.0 server, A2A agent cards & handoff envelopes, Google ADK / MS Agent adapters
8. **API Management Center** (`api-management/`) — REST registry, GraphQL `/graphql`, gRPC `.proto`, async event queue, Kong/WSO2/MuleSoft/Apigee/Okta adapter profiles
9. **Cloud & Deployment Center** (`cloud-lab/`) — Docker Compose, Kubernetes/Minikube YAML, offline Azure/Cloud Run/ECS/Lambda config generators (no cloud calls or deployment)
10. **Distributed Architecture** (`cloud-lab/`) — Load balancing & circuit-breaker fault-tolerance simulator
11. **Observability Center** (`observability/`) — Live OpenTelemetry spans, Prometheus `/metrics`, Grafana dashboard JSON, CPU/RAM health
12. **Evaluation & Reliability** (`evaluation/`) — RAGAS-style metrics, LLM-as-a-Judge rubric, model benchmarks
13. **Cybersecurity Center** (`cybersecurity/`) — OWASP Top 10 static scanner, prompt-injection guardrail firewall, intentionally vulnerable demo target
14. **IAM Center** (`iam/`) — PBKDF2-SHA256 hashing, HS256 JWT, RBAC, OIDC discovery, Keycloak realm export, audit logs
15. **Enterprise AI Dashboard** (`frontend/`) — Unified React + TypeScript dark-mode control plane across all modules

### Local Multimodal Inference

The Inference Engine provides image Q&A through an already-installed Ollama vision model and PCM WAV transcription through an already-cached/local Transformers Whisper checkpoint. Image requests are limited to PNG/JPEG/WebP up to 8 MiB; audio accepts PCM WAV up to 8 MiB and 10 minutes. Models are never downloaded automatically, and requests are not sent to paid or hosted AI APIs. Install Ollama and a vision model locally, and pre-cache a Whisper checkpoint before using these features.

## Running Automated Tests
```powershell
cd c:\Users\kusha\AstraOS
pytest -v
```

## Optional Enterprise Stack (Docker Compose)
To switch from local SQLite/fallbacks to PostgreSQL + Qdrant + Redis + Keycloak + Prometheus + Grafana:
```powershell
docker compose -f infrastructure/docker/docker-compose.yml up -d
```

The Compose stack includes the React frontend at `http://localhost:5173`, backend API at
`http://localhost:8000`, PostgreSQL, Qdrant, Redis, Keycloak, Prometheus, Grafana, and an HTTPS Nginx gateway.
Grafana is provisioned automatically with the AstraOS Prometheus datasource and the Enterprise AI dashboard.

The full-stack Compose launcher also starts self-hosted n8n at `http://localhost:5678`.
It is bound to localhost, has telemetry/template lookups disabled, and is attached to an
internal Docker network with access only to the AstraOS backend. From an n8n HTTP Request
node, call AstraOS using `http://backend:8000/api/v1/...`. The n8n data volume persists
workflows and credentials across restarts. This is local workflow automation only; it does
not use n8n Cloud or call paid AI providers. Manually adding external services to workflows
or deploying generated cloud configs can still incur charges.

The cybersecurity API also exposes a live Bandit integration at `POST /api/v1/security/bandit`
when the Bandit CLI is installed.

Use the Windows full-stack launcher for Docker Compose:
```powershell
.\start-full-stack.ps1
.\stop-full-stack.ps1
```

Use the local smoke test while the backend is running:
```powershell
.\tests\test_smoke.ps1
```

For Minikube, deploy the Kubernetes stack with:
```powershell
.\infrastructure\kubernetes\deploy-minikube.ps1
```

Generate the local development TLS certificate before starting the HTTPS gateway:
```powershell
.\infrastructure\docker\generate-certs.ps1
```

For a local Kubernetes deployment, update the secrets and container registry references in
`infrastructure/kubernetes/astraos-stack.yaml`, then apply it to a cluster:
```powershell
kubectl apply -f infrastructure/kubernetes/astraos-stack.yaml
```
