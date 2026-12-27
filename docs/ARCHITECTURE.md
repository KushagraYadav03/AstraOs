# AstraOS Architecture Blueprint

## High-Level Data Flow

```text
USER
 │
 ▼
React + TypeScript Enterprise Dashboard (Module 15) :5173
 │
 ▼
FastAPI API Gateway (REST /api/v1, GraphQL /graphql, gRPC .proto, Prometheus /metrics) :8000
 │
 ├── Module 14: IAM (JWT HS256, PBKDF2-SHA256, RBAC, OIDC Discovery, Keycloak Realm)
 ├── Module 1:  AI Model Studio (NumPy/Sklearn: ML, GPT, BERT, ViT, MoE, Mamba, DDPM, VAE, GAN, JEPA)
 ├── Module 2:  Training & Fine-Tuning Lab (SFT, LoRA, QLoRA, DPO, GRPO, RLHF, RLVR, Distillation)
 ├── Module 3:  Inference Engine (loopback-only Ollama/vLLM, local reasoning modes, Transformers inference/speculative decoding/quantization/KV strategies, semantic cache, Ollama vision, local Whisper transcription)
 ├── Module 4:  Context & AI Memory Engine (budget, rot curve, compaction, 4-tier memory)
 ├── Module 5:  Enterprise RAG Engine (chunking, BM25 + TF-IDF vector RRF, rerank, GraphRAG)
 ├── Module 6-7: Multi-Agent Studio & Harness (8 agents, LangGraph StateGraph, HITL, MCP, A2A)
 ├── Module 8:  API Management (registry, event queue, Kong/WSO2/MuleSoft/Apigee/Okta adapters)
 ├── Module 9-10: Cloud & Distributed Systems (K8s YAML gen, circuit breaker/LB sim, AWS/Azure/GCP)
 ├── Module 11: Observability (OpenTelemetry spans, Prometheus metrics, Grafana dashboard, psutil)
 ├── Module 12: Evaluation (RAGAS metrics, LLM-as-a-Judge rubric, benchmarks)
 └── Module 13: Cybersecurity (OWASP Top 10 static scanner, prompt-injection guardrail, demo target)
```

## Persistence Layer
- **Default (Zero-Config)**: SQLite (`data/astraos.db`) with WAL mode and foreign keys enforced.
- **Enterprise Scale**: PostgreSQL 16 + Qdrant Vector DB + Redis via `infrastructure/docker/docker-compose.yml`.
- **Schema**: All 22 entities defined in `backend/app/database/models.py`.

## Security Posture
- Default credentials exist strictly for local dev/demo (`admin`, `developer`, `viewer`) and should be rotated immediately before any shared deployment.
- AI-generated code and user-supplied code are never executed; static scans inspect text via regex/AST rules.
- Sensitive agent workflows trigger Human-in-the-Loop (`awaiting_approval`) gates before completion.
