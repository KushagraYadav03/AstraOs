"""Module 3: Advanced Inference Engine.

Provides loopback-only Ollama/vLLM inference, bounded local reasoning modes, optional
Transformers speculative decoding/quantization/KV strategies, model routing, and semantic caching.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import time
import base64
import io
import threading
import wave
from collections import OrderedDict
from functools import lru_cache
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import httpx


def _is_local_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.username or parsed.password or not parsed.hostname:
        return False
    if parsed.hostname.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(parsed.hostname).is_loopback
    except ValueError:
        return False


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
_MAX_MULTIMODAL_BYTES = 8 * 1024 * 1024
_ASR_PIPELINE_LOCK = threading.Lock()


def check_ollama_status(ollama_url: str = "http://localhost:11434") -> Dict[str, Any]:
    if not _is_local_url(ollama_url):
        return {
            "available": False,
            "url": ollama_url,
            "models": [],
            "error": "Only loopback Ollama URLs are allowed in zero-billing mode.",
        }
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


def check_vllm_status(vllm_url: str = "http://127.0.0.1:8001") -> Dict[str, Any]:
    if not _is_local_url(vllm_url):
        return {
            "available": False,
            "url": vllm_url,
            "models": [],
            "error": "Only loopback vLLM URLs are allowed in zero-billing mode.",
        }
    try:
        with httpx.Client(timeout=1.2) as client:
            resp = client.get(f"{vllm_url.rstrip('/')}/v1/models")
            if resp.status_code == 200:
                models = [item.get("id") for item in resp.json().get("data", []) if item.get("id")]
                return {"available": True, "url": vllm_url, "models": models}
    except httpx.HTTPError as exc:
        return {"available": False, "url": vllm_url, "models": [], "error": str(exc)}
    return {"available": False, "url": vllm_url, "models": [], "error": "Local vLLM server is unavailable."}


def run_ollama_vision(
    prompt: str,
    image_base64: str,
    model: str,
    ollama_url: str = "http://localhost:11434",
) -> Dict[str, Any]:
    if not _is_local_url(ollama_url):
        raise ValueError("Only loopback Ollama URLs are allowed for multimodal inference.")
    if not prompt.strip() or not model.strip():
        raise ValueError("A prompt and an installed local vision model are required.")
    if len(image_base64) > ((_MAX_MULTIMODAL_BYTES + 2) // 3) * 4:
        raise ValueError("Image exceeds the 8 MiB limit.")
    try:
        image = base64.b64decode(image_base64, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("image_base64 must contain valid base64 data.") from exc
    if not image or len(image) > _MAX_MULTIMODAL_BYTES:
        raise ValueError("Image must be non-empty and no larger than 8 MiB.")
    if not (
        image.startswith(b"\x89PNG\r\n\x1a\n")
        or image.startswith(b"\xff\xd8\xff")
        or (image.startswith(b"RIFF") and image[8:12] == b"WEBP")
    ):
        raise ValueError("Only PNG, JPEG, and WebP images are supported.")

    status = check_ollama_status(ollama_url)
    if not status["available"]:
        raise RuntimeError("Local Ollama is unavailable; start it and install a vision model first.")
    selected_model = model.strip()
    if selected_model not in status["models"]:
        raise RuntimeError(f"Vision model '{selected_model}' is not installed in local Ollama.")

    start = time.perf_counter()
    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{ollama_url.rstrip('/')}/api/chat",
                json={
                    "model": selected_model,
                    "stream": False,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt.strip(),
                            "images": [image_base64],
                        }
                    ],
                },
            )
            response.raise_for_status()
            answer = response.json().get("message", {}).get("content", "").strip()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Local Ollama vision request failed: {exc}") from exc
    except (AttributeError, TypeError) as exc:
        raise RuntimeError("Local Ollama returned an invalid vision response.") from exc
    if not answer:
        raise RuntimeError("Local vision model returned an empty response.")

    return {
        "model": selected_model,
        "backend": "ollama-vision-local",
        "response": answer,
        "latency_ms": round((time.perf_counter() - start) * 1000.0, 2),
        "local_cost_usd": 0.0,
    }


def _read_pcm_wav(audio_bytes: bytes):
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wav_file:
            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()
            frame_count = wav_file.getnframes()
            if wav_file.getcomptype() != "NONE" or sample_width != 2:
                raise ValueError("Audio must be an uncompressed 16-bit PCM WAV file.")
            if channels not in {1, 2} or not 8_000 <= sample_rate <= 96_000:
                raise ValueError("WAV must be mono/stereo with a sample rate from 8 to 96 kHz.")
            if frame_count < 1 or frame_count / sample_rate > 600:
                raise ValueError("Audio duration must be between 0 and 600 seconds.")
            pcm = wav_file.readframes(frame_count)
    except (wave.Error, EOFError) as exc:
        raise ValueError("Audio must be a valid PCM WAV file.") from exc

    if len(pcm) != frame_count * channels * sample_width:
        raise ValueError("WAV audio data is incomplete.")

    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("Local audio transcription requires NumPy.") from exc

    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    if channels == 2:
        samples = samples.reshape(-1, 2).mean(axis=1)
    if sample_rate != 16_000:
        resampled_length = max(1, round(len(samples) * 16_000 / sample_rate))
        samples = np.interp(
            np.linspace(0, len(samples) - 1, resampled_length),
            np.arange(len(samples)),
            samples,
        ).astype(np.float32)
    return samples, 16_000


@lru_cache(maxsize=1)
def _load_local_whisper_pipeline(model: str):
    try:
        import torch
        from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline
    except ImportError as exc:
        raise RuntimeError("Local transcription requires the installed torch and transformers packages.") from exc

    try:
        processor = AutoProcessor.from_pretrained(model, local_files_only=True)
        speech_model = AutoModelForSpeechSeq2Seq.from_pretrained(model, local_files_only=True)
        device = 0 if torch.cuda.is_available() else -1
        return pipeline(
            "automatic-speech-recognition",
            model=speech_model,
            tokenizer=processor.tokenizer,
            feature_extractor=processor.feature_extractor,
            device=device,
        )
    except OSError as exc:
        raise RuntimeError(
            "Whisper checkpoint must already be present in the local Hugging Face cache or a local directory."
        ) from exc


def transcribe_local_audio(audio_base64: str, model: str = "openai/whisper-tiny") -> Dict[str, Any]:
    if not model.strip():
        raise ValueError("A local Whisper model name or directory is required.")
    if len(audio_base64) > ((_MAX_MULTIMODAL_BYTES + 2) // 3) * 4:
        raise ValueError("Audio exceeds the 8 MiB limit.")
    try:
        audio_bytes = base64.b64decode(audio_base64, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("audio_base64 must contain valid base64 data.") from exc
    if not audio_bytes or len(audio_bytes) > _MAX_MULTIMODAL_BYTES:
        raise ValueError("Audio must be non-empty and no larger than 8 MiB.")

    samples, sample_rate = _read_pcm_wav(audio_bytes)
    start = time.perf_counter()
    with _ASR_PIPELINE_LOCK:
        transcriber = _load_local_whisper_pipeline(model.strip())
        result = transcriber({"raw": samples, "sampling_rate": sample_rate})
    transcript = result.get("text", "").strip()
    if not transcript:
        raise RuntimeError("Local Whisper model returned an empty transcription.")
    return {
        "model": model.strip(),
        "backend": "transformers-whisper-local",
        "transcript": transcript,
        "latency_ms": round((time.perf_counter() - start) * 1000.0, 2),
        "local_cost_usd": 0.0,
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


def _run_transformers_local(
    prompt: str,
    model: str,
    draft_model: str,
    num_ctx: int,
    max_tokens: int,
    quantization: str,
    kv_cache_impl: str,
) -> str:
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError("Local Transformers inference requires the installed torch and transformers packages.") from exc

    quantization_config = None
    if quantization != "none":
        if not torch.cuda.is_available():
            raise RuntimeError("BitsAndBytes inference quantization requires a local CUDA GPU.")
        try:
            from transformers import BitsAndBytesConfig
        except ImportError as exc:
            raise RuntimeError("Install bitsandbytes locally to use 4-bit or 8-bit inference quantization.") from exc
        quantization_options: Dict[str, Any] = {
            "load_in_4bit": quantization == "4bit",
            "load_in_8bit": quantization == "8bit",
        }
        if quantization == "4bit":
            quantization_options["bnb_4bit_compute_dtype"] = torch.float16
            quantization_options["bnb_4bit_quant_type"] = "nf4"
        quantization_config = BitsAndBytesConfig(**quantization_options)

    try:
        tokenizer = AutoTokenizer.from_pretrained(model, local_files_only=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if device == "cuda" else torch.float32
        load_options: Dict[str, Any] = {
            "local_files_only": True,
            "torch_dtype": dtype,
        }
        if quantization_config:
            load_options["quantization_config"] = quantization_config
            load_options["device_map"] = "auto"
        target = AutoModelForCausalLM.from_pretrained(model, **load_options)
        assistant = AutoModelForCausalLM.from_pretrained(draft_model, **load_options) if draft_model else None
        if not quantization_config:
            target = target.to(device)
            if assistant:
                assistant = assistant.to(device)
    except ImportError as exc:
        if quantization != "none":
            raise RuntimeError("Local inference quantization requires the bitsandbytes package.") from exc
        raise RuntimeError("A local model dependency is missing while loading the checkpoint.") from exc
    except OSError as exc:
        raise RuntimeError(
            "The selected model checkpoints must already exist in the local Hugging Face cache or on disk."
        ) from exc

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=num_ctx,
    ).to(device)
    generation_options: Dict[str, Any] = {
        "max_new_tokens": max_tokens,
        "cache_implementation": kv_cache_impl,
    }
    if assistant:
        generation_options["assistant_model"] = assistant
    if kv_cache_impl == "static":
        generation_options["cache_config"] = {
            "max_cache_len": inputs["input_ids"].shape[-1] + max_tokens,
        }
    try:
        output = target.generate(**inputs, **generation_options)
    except TypeError as exc:
        raise RuntimeError("The installed Transformers version does not support assisted generation.") from exc
    return tokenizer.decode(output[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True).strip()


def _consensus_score(candidate: str, candidates: List[str]) -> float:
    words = lambda text: set(re.findall(r"\w+", text.lower()))
    candidate_words = words(candidate)
    if not candidate_words or len(candidates) < 2:
        return 0.0
    scores = []
    for other in candidates:
        other_words = words(other)
        scores.append(len(candidate_words & other_words) / max(len(candidate_words | other_words), 1))
    return sum(scores) / len(scores) if scores else 0.0


def _parse_rlm_subtasks(response: str, max_subtasks: int) -> List[str]:
    text = response.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise RuntimeError("The local model did not return a valid RLM JSON plan.")
    try:
        payload = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise RuntimeError("The local model returned malformed RLM JSON.") from exc
    subtasks = payload.get("subtasks") if isinstance(payload, dict) else None
    if not isinstance(subtasks, list):
        raise RuntimeError("The RLM plan must contain a 'subtasks' array.")
    clean = [item.strip() for item in subtasks if isinstance(item, str) and item.strip()]
    if not clean:
        raise RuntimeError("The local RLM planner returned no usable subtasks.")
    return clean[:max_subtasks]


def _run_local_rlm(
    prompt: str,
    model: str,
    backend: str,
    ollama_url: str,
    vllm_url: str,
    num_ctx: int,
    max_tokens: int,
    max_subtasks: int,
) -> Dict[str, Any]:
    planner = run_inference(
        f"Decompose this task into at most {max_subtasks} independent, answerable subtasks. "
        f"Return only JSON in the form {{\"subtasks\": [\"...\"]}}. Task: {prompt}",
        model=model,
        use_cache=False,
        ollama_url=ollama_url,
        backend=backend,
        vllm_url=vllm_url,
        num_ctx=num_ctx,
        max_tokens=min(max_tokens, 512),
        reasoning_mode="standard",
    )
    subtasks = _parse_rlm_subtasks(planner["response"], max_subtasks)
    results = [
        run_inference(
            subtask,
            model=model,
            use_cache=False,
            ollama_url=ollama_url,
            backend=backend,
            vllm_url=vllm_url,
            num_ctx=num_ctx,
            max_tokens=max_tokens,
            reasoning_mode="cot",
        )
        for subtask in subtasks
    ]
    synthesis_prompt = (
        f"Answer the original task using these locally computed subtask results. "
        f"Do not invent unsupported details.\nOriginal task: {prompt}\n"
        + "\n".join(f"Subtask {index + 1}: {result['response']}" for index, result in enumerate(results))
    )
    final = run_inference(
        synthesis_prompt,
        model=model,
        use_cache=False,
        ollama_url=ollama_url,
        backend=backend,
        vllm_url=vllm_url,
        num_ctx=num_ctx,
        max_tokens=max_tokens,
        reasoning_mode="cot",
    )
    final.update({
        "reasoning_mode": "rlm",
        "subtasks": subtasks,
        "local_model_calls": len(results) + 2,
        "tokens_in": sum(call.get("tokens_in", 0) for call in [planner, *results, final]),
        "tokens_out": sum(call.get("tokens_out", 0) for call in [planner, *results, final]),
        "latency_ms": round(sum(call.get("latency_ms", 0.0) for call in [planner, *results, final]), 2),
        "local_cost_usd": 0.0,
    })
    return final


def run_inference(
    prompt: str,
    model: str = "auto",
    use_cache: bool = True,
    ollama_url: str = "http://localhost:11434",
    backend: str = "auto",
    vllm_url: str = "http://127.0.0.1:8001",
    num_ctx: int = 4096,
    max_tokens: int = 512,
    draft_model: str = "",
    reasoning_mode: str = "standard",
    num_candidates: int = 3,
    max_subtasks: int = 4,
    temperature: float = 0.2,
    quantization: str = "none",
    kv_cache_impl: str = "dynamic",
) -> Dict[str, Any]:
    if backend not in {"auto", "ollama", "vllm", "transformers", "transformers-speculative"}:
        raise ValueError(f"Unsupported inference backend: {backend}")
    if num_ctx < 256 or max_tokens < 1:
        raise ValueError("num_ctx must be at least 256 and max_tokens must be positive.")
    if reasoning_mode not in {"standard", "cot", "test-time-scaling", "rlm"}:
        raise ValueError(f"Unsupported reasoning mode: {reasoning_mode}")
    if not 2 <= num_candidates <= 8 or not 1 <= max_subtasks <= 6:
        raise ValueError("num_candidates must be 2-8 and max_subtasks must be 1-6.")
    if not 0 <= temperature <= 2:
        raise ValueError("temperature must be between 0 and 2.")
    if quantization not in {"none", "4bit", "8bit"}:
        raise ValueError("quantization must be none, 4bit, or 8bit.")
    if kv_cache_impl not in {"dynamic", "static", "offloaded"}:
        raise ValueError("kv_cache_impl must be dynamic, static, or offloaded.")
    if quantization != "none" and backend not in {"transformers", "transformers-speculative"}:
        raise ValueError("Runtime quantization is available only in a local Transformers backend; use a pre-quantized Ollama/vLLM model otherwise.")
    if backend == "transformers-speculative" and not draft_model.strip():
        raise ValueError("A local draft_model is required for speculative decoding.")
    if backend in {"transformers", "transformers-speculative"} and model == "auto":
        raise ValueError("A local target model must be selected for Transformers inference.")
    if reasoning_mode in {"test-time-scaling", "rlm"} and backend not in {"ollama", "vllm"}:
        raise ValueError("Test-time scaling and RLM require an explicitly selected local Ollama or vLLM backend.")

    start = time.perf_counter()
    routing = route_model(prompt, model)
    selected_model = routing["selected_model"]
    cache_model = f"{backend}:{selected_model}:{draft_model}:{reasoning_mode}:{num_candidates}:{max_subtasks}:{num_ctx}:{max_tokens}:{temperature}"

    if use_cache:
        cached = CACHE.get(prompt, cache_model)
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

    if reasoning_mode == "test-time-scaling":
        if model == "auto":
            status = check_ollama_status(ollama_url) if backend == "ollama" else check_vllm_status(vllm_url)
            if not status["available"] or not status["models"]:
                raise RuntimeError(status.get("error", "No local model is available for test-time scaling."))
            selected_model = status["models"][0]
        candidates = [
            run_inference(
                prompt,
                model=selected_model,
                use_cache=False,
                ollama_url=ollama_url,
                backend=backend,
                vllm_url=vllm_url,
                num_ctx=num_ctx,
                max_tokens=max_tokens,
                reasoning_mode="cot",
                temperature=min(2.0, temperature + (index * 0.25)),
            )
            for index in range(num_candidates)
        ]
        best = max(
            candidates,
            key=lambda item: _consensus_score(
                item["response"],
                [candidate["response"] for candidate in candidates],
            ),
        )
        best.update({
            "reasoning_mode": reasoning_mode,
            "candidates_considered": num_candidates,
            "tokens_in": sum(item["tokens_in"] for item in candidates),
            "tokens_out": sum(item["tokens_out"] for item in candidates),
            "latency_ms": round((time.perf_counter() - start) * 1000.0, 2),
            "consensus_score": round(
                _consensus_score(best["response"], [item["response"] for item in candidates]),
                4,
            ),
            "local_cost_usd": 0.0,
        })
        if use_cache:
            CACHE.put(prompt, cache_model, best["response"], best["tokens_in"], best["tokens_out"])
        return best

    if reasoning_mode == "rlm":
        if model == "auto":
            status = check_ollama_status(ollama_url) if backend == "ollama" else check_vllm_status(vllm_url)
            if not status["available"] or not status["models"]:
                raise RuntimeError(status.get("error", "No local model is available for RLM."))
            selected_model = status["models"][0]
        result = _run_local_rlm(
            prompt,
            selected_model,
            backend,
            ollama_url,
            vllm_url,
            num_ctx,
            max_tokens,
            max_subtasks,
        )
        if use_cache:
            CACHE.put(prompt, cache_model, result["response"], result["tokens_in"], result["tokens_out"])
        return result

    inference_prompt = (
        f"Solve the task carefully. Provide the key reasoning steps and a concise final answer.\nTask: {prompt}"
        if reasoning_mode == "cot"
        else prompt
    )

    reply_text = ""
    backend_used = "local-fallback"

    if backend in {"transformers", "transformers-speculative"}:
        reply_text = _run_transformers_local(
            inference_prompt,
            selected_model,
            draft_model if backend == "transformers-speculative" else "",
            num_ctx,
            max_tokens,
            quantization,
            kv_cache_impl,
        )
        backend_used = f"{backend}-local"
    elif backend == "vllm":
        status = check_vllm_status(vllm_url)
        if not status["available"]:
            raise RuntimeError(status.get("error", "Local vLLM server is unavailable."))
        vllm_model = selected_model if selected_model in status["models"] else (
            status["models"][0] if model == "auto" and status["models"] else None
        )
        if not vllm_model:
            raise RuntimeError(f"Model '{selected_model}' is not served by the local vLLM server.")
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(
                    f"{vllm_url.rstrip('/')}/v1/chat/completions",
                    json={
                        "model": vllm_model,
                        "messages": [{"role": "user", "content": inference_prompt}],
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                    },
                )
                response.raise_for_status()
                reply_text = response.json()["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Local vLLM request failed: {exc}") from exc
        backend_used = "vllm-local"
        selected_model = vllm_model
    elif backend in {"auto", "ollama"}:
        ollama_status = check_ollama_status(ollama_url)
        if backend == "ollama" and not ollama_status["available"]:
            raise RuntimeError(ollama_status.get("error", "Local Ollama server is unavailable."))
        if ollama_status["available"] and selected_model in ollama_status["models"]:
            try:
                with httpx.Client(timeout=20.0) as client:
                    r = client.post(
                        f"{ollama_url.rstrip('/')}/api/generate",
                        json={
                            "model": selected_model,
                            "prompt": inference_prompt,
                            "stream": False,
                            "options": {"num_ctx": num_ctx, "num_predict": max_tokens, "temperature": temperature},
                        },
                    )
                    r.raise_for_status()
                    reply_text = r.json().get("response", "").strip()
                    backend_used = "ollama"
            except httpx.HTTPError as exc:
                if backend == "ollama":
                    raise RuntimeError(f"Local Ollama request failed: {exc}") from exc
        elif backend == "ollama":
            raise RuntimeError(f"Model '{selected_model}' is not installed in local Ollama.")

    if not reply_text:
        reply_text = _local_fallback_reply(prompt, selected_model)

    tokens_in = max(1, int(len(prompt.split()) * 1.3))
    tokens_out = max(1, int(len(reply_text.split()) * 1.3))
    if use_cache:
        CACHE.put(prompt, cache_model, reply_text, tokens_in, tokens_out)

    latency = (time.perf_counter() - start) * 1000.0
    return {
        "model": selected_model,
        "routing_reason": routing["reason"],
        "backend": backend_used,
        "cache_hit": False,
        "cache_type": "none",
        "reasoning_mode": reasoning_mode,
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
        ("FP32", 4.0),
        ("FP16 / BF16", 2.0),
        ("INT8", 1.0),
        ("Q4_K_M", 0.58),
        ("NF4 (QLoRA)", 0.53),
    ]
    rows = []
    for fmt, bpp in quant_formats:
        weights_gb = (params_billions * 1e9 * bpp) / (1024 ** 3)
        kv_bytes = 2 * layers * hidden_dim * seq_len * batch_size * 2  # FP16 K+V
        kv_gb = kv_bytes / (1024 ** 3)
        rows.append({
            "format": fmt,
            "bytes_per_param": bpp,
            "weights_vram_gb": round(weights_gb, 2),
            "kv_cache_fp16_gb": round(kv_gb, 2),
            "total_vram_gb": round(weights_gb + kv_gb, 2),
        })
    return {
        "params_billions": params_billions,
        "layers": layers,
        "hidden_dim": hidden_dim,
        "seq_len": seq_len,
        "batch_size": batch_size,
        "formats": rows,
        "notes": [
            "VRAM figures are theoretical estimates and exclude runtime overhead.",
            "Quantization must already be present in the selected local model; this endpoint does not quantize weights.",
            "Speculative decoding is available through the local Transformers backend when target and draft checkpoints are already present.",
        ],
        "cache_stats": CACHE.stats(),
    }
