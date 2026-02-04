from __future__ import annotations

import hashlib
from typing import List

from app.core.config import settings


def _hash_to_floats(text: str, dim: int) -> List[float]:
    """
    Deterministic "embedding" for MVP:
    - Hash the text into bytes
    - Expand to `dim` floats in [-1, 1]
    This lets us build the full vector pipeline without calling any external API.
    """
    h = hashlib.sha256(text.encode("utf-8")).digest()
    out: List[float] = []
    seed = h

    while len(out) < dim:
        seed = hashlib.sha256(seed).digest()
        for b in seed:
            # map byte 0..255 -> -1..1
            out.append((b / 127.5) - 1.0)
            if len(out) >= dim:
                break

    return out


def embed_text(text: str) -> List[float]:
    provider = settings.embeddings_provider.lower()

    if provider == "stub":
        return _hash_to_floats(text, settings.embeddings_dim)

    # Later: provider == "openai"
    raise NotImplementedError("Only stub embeddings are enabled right now.")


def build_embedding_text(kind: str, *, domain: str, context: str, constraints: str, rationale: str, chosen_option: str, tags: list[str]) -> str:
    """
    Build embedding input texts (3 layers).
    """
    domain = domain.strip().lower()
    tags_s = ", ".join([t.strip().lower() for t in tags])

    if kind == "context":
        return f"[DOMAIN]: {domain}\n[PROBLEM]: {context.strip()}\n[TAGS]: {tags_s}"

    if kind == "constraints":
        return f"[DOMAIN]: {domain}\n[CONSTRAINTS]: {constraints.strip()}\n[TAGS]: {tags_s}"

    if kind == "rationale":
        return f"[DOMAIN]: {domain}\n[CHOICE]: {chosen_option.strip()}\n[WHY]: {rationale.strip()}\n[TAGS]: {tags_s}"

    raise ValueError(f"Unknown embedding kind: {kind}")
