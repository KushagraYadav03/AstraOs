"""Module 4: Context Engineering and AI Memory Engine.

Implements context window budgeting, salience-based compaction, context rot diagnostics,
prompt compression, and multi-tier memory relevance ranking.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List


_FILLER_PHRASES = [
    r"\bplease\s+kindly\b",
    r"\bin\s+order\s+to\b",
    r"\bas\s+a\s+matter\s+of\s+fact\b",
    r"\bit\s+is\s+important\s+to\s+note\s+that\b",
    r"\bfor\s+all\s+intents\s+and\s+purposes\b",
    r"\bactually\b",
    r"\bbasically\b",
    r"\breally\b",
    r"\bjust\s+wanted\s+to\s+ask\b",
]


def estimate_tokens(text: str) -> int:
    if not text.strip():
        return 0
    return max(1, int(len(re.findall(r"\w+|[^\w\s]", text)) * 1.15))


def compress_prompt(prompt: str) -> Dict[str, Any]:
    original_tokens = estimate_tokens(prompt)
    compressed = prompt
    for pat in _FILLER_PHRASES:
        compressed = re.sub(pat, "", compressed, flags=re.IGNORECASE)
    compressed = re.sub(r"\s{2,}", " ", compressed).strip()
    compressed = re.sub(r"\s+([,.;:?!])", r"\1", compressed)
    new_tokens = estimate_tokens(compressed)
    saved = max(0, original_tokens - new_tokens)
    return {
        "original_prompt": prompt,
        "compressed_prompt": compressed,
        "original_tokens": original_tokens,
        "compressed_tokens": new_tokens,
        "tokens_saved": saved,
        "compression_ratio_pct": round((saved / max(original_tokens, 1)) * 100, 1),
    }


def analyze_context_window(
    items: List[str],
    max_window_tokens: int = 4096,
    target_utilization: float = 0.75,
) -> Dict[str, Any]:
    token_counts = [estimate_tokens(item) for item in items]
    total_tokens = sum(token_counts)
    utilization = total_tokens / max(max_window_tokens, 1)

    # Context rot simulation: lost-in-the-middle penalty when utilization grows
    positions = []
    n = len(items)
    for i, tc in enumerate(token_counts):
        rel_pos = i / max(n - 1, 1) if n > 1 else 0.0
        # U-shaped attention curve: start/end retained better than middle
        u_curve = 1.0 - 0.35 * (4.0 * rel_pos * (1.0 - rel_pos))
        rot_factor = max(0.35, u_curve - max(0.0, utilization - 0.6) * 0.4)
        positions.append({
            "index": i,
            "tokens": tc,
            "retention_score": round(rot_factor, 3),
            "zone": "start_high" if rel_pos < 0.2 else "end_high" if rel_pos > 0.8 else "middle_risk",
        })

    # Compaction: retain highest-density sentences if over budget
    budget = int(max_window_tokens * target_utilization)
    compacted_items: List[str] = []
    used = 0
    for item, tc in zip(items, token_counts):
        if used + tc <= budget:
            compacted_items.append(item)
            used += tc
        elif budget - used > 12:
            words = item.split()
            allowed_words = max(8, int((budget - used) / 1.2))
            compacted_items.append(" ".join(words[:allowed_words]) + " ...")
            used = budget
            break

    return {
        "max_window_tokens": max_window_tokens,
        "total_tokens": total_tokens,
        "utilization_pct": round(utilization * 100, 1),
        "context_rot_risk": "high" if utilization > 0.85 else "moderate" if utilization > 0.55 else "low",
        "position_retention": positions,
        "compacted_tokens": used,
        "compacted_preview": compacted_items,
        "needs_compaction": total_tokens > budget,
    }


def score_memories(query: str, memories: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
    q_terms = {t.lower() for t in re.findall(r"\w+", query) if len(t) > 2}
    scored = []
    for mem in memories:
        content = f"{mem.get('key', '')} {mem.get('content', '')}"
        m_terms = {t.lower() for t in re.findall(r"\w+", content) if len(t) > 2}
        overlap = len(q_terms & m_terms) / max(len(q_terms), 1) if q_terms else 0.0
        importance = float(mem.get("importance", 0.5))
        score = round(0.65 * overlap + 0.35 * importance, 4)
        scored.append({**mem, "relevance_score": score})
    scored.sort(key=lambda x: x["relevance_score"], reverse=True)
    return scored[:top_k]
