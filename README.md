# AstraOS — Autonomous Enterprise AI Operating System

A unified, zero-budget, open-source enterprise AI engineering platform implementing **all 15 modules** and **all 22 relational database entities** from the AstraOS Project Synopsis.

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
3. **Advanced Inference Engine** (`inference-engine/`) — Loopback-only Ollama/vLLM, local CoT/test-time scaling/RLM-style modes, Transformers inference/speculative decoding and optional 4/8-bit quantization, KV-cache strategies, routing and semantic cache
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
