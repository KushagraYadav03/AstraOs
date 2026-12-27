"""Module 3: Advanced Inference Engine.

Provides local LLM inference via Ollama when running (with graceful zero-budget local fallback),
quantization VRAM math, KV cache sizing, speculative decoding speedup, model routing, and caching.
"""
from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from typing import Any, Dict, Optional

import httpx


class _SemanticPromptCache:
    def __init__(self, max_size: int = 128) -> None:
        self._store: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self.max_size = max_size
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _norm_tokens(text: str) -> set[str]:
        return {w.lower().strip(".,?!;:") for w in text.split() if len(w) > 2}

    def get(self, prompt: str, model: str, threshold: float = 0.85) -> Optional[Dict[str, Any]]:
        key = hashlib.sha256(f"{model}:{prompt.strip().lower()}".encode("utf-8")).hexdigest()
        if key in self._store:
            self._store.move_to_end(key)
            self.hits += 1
            return {**self._store[key], "cache_hit": True, "cache_type": "exact"}

        p_tokens = self._norm_tokens(prompt)
        if p_tokens:
            for item in reversed(self._store.values()):
                if item["model"] != model:
                    continue
                q_tokens = item["tokens"]
                if not q_tokens:
                    continue
                jaccard = len(p_tokens & q_tokens) / max(len(p_tokens | q_tokens), 1)
                if jaccard >= threshold:
                    self.hits += 1
                    return {**item, "cache_hit": True, "cache_type": f"semantic ({jaccard:.2f})"}

        self.misses += 1
        return None

    def put(self, prompt: str, model: str, response: str, tokens_in: int, tokens_out: int) -> None:
        key = hashlib.sha256(f"{model}:{prompt.strip().lower()}".encode("utf-8")).hexdigest()
        self._store[key] = {
            "model": model,
            "response": response,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "tokens": self._norm_tokens(prompt),
        }
        if len(self._store) > self.max_size:
            self._store.popitem(last=False)

    def stats(self) -> Dict[str, Any]:
        total = self.hits + self.misses
        return {
            "entries": len(self._store),
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": round((self.hits / total) * 100, 1) if total else 0.0,
        }


CACHE = _SemanticPromptCache()


def check_ollama_status(ollama_url: str = "http://localhost:11434") -> Dict[str, Any]:
    try:
        with httpx.Client(timeout=1.2) as client:
            resp = client.get(f"{ollama_url.rstrip('/')}/api/tags")
            if resp.status_code == 200:
                models = [m.get("name") for m in resp.json().get("models", [])]
                return {"available": True, "url": ollama_url, "models": models}
    except Exception:
        pass
    return {
        "available": False,
        "url": ollama_url,
        "models": [],
        "fallback": "Built-in AstraOS local synthesizer active (zero-budget mode).",
    }


def route_model(prompt: str, preference: str = "auto") -> Dict[str, str]:
    if preference and preference != "auto":
        return {"selected_model": preference, "reason": "Explicit user model selection"}
    lower = prompt.lower()
    if any(k in lower for k in ("code", "python", "sql", "function", "debug", "api", "fastapi")):
        return {"selected_model": "astra-coder-local", "reason": "Code/engineering intent detected"}
    if any(k in lower for k in ("security", "owasp", "xss", "injection", "vulnerability")):
        return {"selected_model": "astra-security-guard", "reason": "Cybersecurity intent detected"}
    if len(prompt.split()) > 60:
        return {"selected_model": "llama3.2:3b", "reason": "Long reasoning prompt routed to larger local SLM"}
    return {"selected_model": "astra-gpt-mini", "reason": "Low-latency query routed to compact local model"}


def _local_fallback_reply(prompt: str, model: str) -> str:
    lower = prompt.lower()
    if "rag" in lower:
        return (
            "[AstraOS Local Engine] RAG retrieves grounded document chunks via hybrid BM25 + vector search "
            "with Reciprocal Rank Fusion (RRF), reranks them, and generates cited responses. "
            "You can test live ingestion and GraphRAG in the Enterprise RAG module."
        )
    if "lora" in lower or "qlora" in lower or "fine-tun" in lower:
        return (
            "[AstraOS Local Engine] LoRA freezes base weights and trains low-rank matrices A and B, cutting trainable "
            "parameters by 98%+. QLoRA combines 4-bit NF4 quantization with LoRA adapters to fine-tune models on modest hardware."
        )
    if "agent" in lower or "mcp" in lower or "a2a" in lower:
        return (
            "[AstraOS Local Engine] AstraOS orchestrates 8 specialized agents using a LangGraph-compatible harness. "
            "MCP standardizes tool/data discovery while A2A standardizes peer-to-peer multi-agent task handoffs with HITL gates."
        )
    if "security" in lower or "owasp" in lower:
        return (
            "[AstraOS Local Engine] Enforce parameterized SQL, output encoding, strong password hashing (PBKDF2/Argon2), "
            "strict JWT verification, RBAC, prompt-injection guardrails, and static code scanning before deploying AI-generated code."
        )
    return (
        f"[AstraOS Local Engine | {model}] Processed prompt locally at $0.00 cost. "
        f"Summary: '{prompt[:120]}{'...' if len(prompt) > 120 else ''}'. "
        "Start Ollama (e.g., `ollama run llama3.2:3b`) anytime to swap in live neural weights seamlessly."
    )


def run_inference(
    prompt: str,
    model: str = "auto",
    use_cache: bool = True,
    ollama_url: str = "http://localhost:11434",
) -> Dict[str, Any]:
    start = time.perf_counter()
    routing = route_model(prompt, model)
    selected_model = routing["selected_model"]

    if use_cache:
        cached = CACHE.get(prompt, selected_model)
        if cached:
            latency = (time.perf_counter() - start) * 1000.0
            return {
                "model": selected_model,
                "routing_reason": routing["reason"],
                "backend": "semantic_cache",
                "cache_hit": True,
                "cache_type": cached["cache_type"],
                "response": cached["response"],
                "tokens_in": cached["tokens_in"],
                "tokens_out": cached["tokens_out"],
                "latency_ms": round(latency, 2),
                "local_cost_usd": 0.0,
                "estimated_cloud_savings_usd": round((cached["tokens_in"] * 0.000003) + (cached["tokens_out"] * 0.000015), 6),
            }

    # Try live Ollama if reachable and model is not purely a built-in demo name
    backend_used = "local-fallback"
    reply_text = ""
    ollama_status = check_ollama_status(ollama_url)
    if ollama_status["available"] and selected_model in ollama_status["models"]:
        try:
            with httpx.Client(timeout=20.0) as client:
                r = client.post(
                    f"{ollama_url.rstrip('/')}/api/generate",
                    json={"model": selected_model, "prompt": prompt, "stream": False},
                )
                if r.status_code == 200:
                    reply_text = r.json().get("response", "").strip()
                    backend_used = "ollama"
        except Exception:
            pass

    if not reply_text:
        reply_text = _local_fallback_reply(prompt, selected_model)

    tokens_in = max(1, int(len(prompt.split()) * 1.3))
    tokens_out = max(1, int(len(reply_text.split()) * 1.3))
    if use_cache:
        CACHE.put(prompt, selected_model, reply_text, tokens_in, tokens_out)

    latency = (time.perf_counter() - start) * 1000.0
    return {
        "model": selected_model,
        "routing_reason": routing["reason"],
        "backend": backend_used,
        "cache_hit": False,
        "cache_type": "none",
        "response": reply_text,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "latency_ms": round(latency, 2),
        "local_cost_usd": 0.0,
        "estimated_cloud_savings_usd": round((tokens_in * 0.000003) + (tokens_out * 0.000015), 6),
    }


def estimate_quantization_and_kv(
    params_billions: float = 7.0,
    layers: int = 32,
    hidden_dim: int = 4096,
    seq_len: int = 4096,
    batch_size: int = 1,
) -> Dict[str, Any]:
    quant_formats = [
        ("FP32", 4.0, 1.0),
        ("FP16 / BF16", 2.0, 1.6),
        ("INT8", 1.0, 2.3),
        ("Q4_K_M", 0.58, 3.1),
        ("NF4 (QLoRA)", 0.53, 2.9),
    ]
    rows = []
    for fmt, bpp, speed_mult in quant_formats:
        weights_gb = (params_billions * 1e9 * bpp) / (1024 ** 3)
        kv_bytes = 2 * layers * hidden_dim * seq_len * batch_size * 2  # FP16 K+V
        kv_gb = kv_bytes / (1024 ** 3)
        rows.append({
            "format": fmt,
            "bytes_per_param": bpp,
            "weights_vram_gb": round(weights_gb, 2),
            "kv_cache_fp16_gb": round(kv_gb, 2),
            "total_vram_gb": round(weights_gb + kv_gb, 2),
            "relative_throughput": f"{speed_mult}x",
        })
    return {
        "params_billions": params_billions,
        "layers": layers,
        "hidden_dim": hidden_dim,
        "seq_len": seq_len,
        "batch_size": batch_size,
        "formats": rows,
        "speculative_decoding_estimate": {
            "draft_model": "0.5B SLM",
            "acceptance_rate": 0.72,
            "k_draft_tokens": 4,
            "expected_speedup": "2.4x",
        },
        "cache_stats": CACHE.stats(),
    }
