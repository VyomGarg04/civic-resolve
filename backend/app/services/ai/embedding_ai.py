import hashlib
import math
import re

from app.services.ai.nexus_client import NexusAIClient


def _deterministic_ngram_embedding(text: str, dim: int = 128) -> list[float]:
    """Deterministic hashed character/word n-gram embedding used only if Nexus embeddings are unavailable."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if not tokens:
        return vec
    features = tokens + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def generate_complaint_embedding(text: str, nexus: NexusAIClient | None = None) -> tuple[list[float], str]:
    """Return (embedding_vector, source_tag) using Nexus AI first, with resilient fallback."""
    clean = (text or "").strip()
    if not clean:
        return _deterministic_ngram_embedding("empty"), "fallback-empty"

    client = nexus or NexusAIClient()
    if client.is_configured:
        try:
            vec = client.embed_text(clean)
            return vec, f"nexus:{client.settings.nexus_embedding_model}"
        except Exception:
            pass
    return _deterministic_ngram_embedding(clean), "fallback-local-ngram"
