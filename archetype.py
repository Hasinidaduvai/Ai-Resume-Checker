"""
Phase 4: Archetype Engine
Converts job descriptions and candidate resumes into a shared
Builder / Researcher / Architect persona distribution so they can
be compared directly (archetype fit).
"""
from backend.taxonomy import ARCHETYPE_KEYWORDS, keyword_score, normalize


def classify_archetype(text: str) -> dict:
    scores = {archetype: keyword_score(text, kws) + 0.01 for archetype, kws in ARCHETYPE_KEYWORDS.items()}
    return normalize(scores)


def archetype_similarity(dist_a: dict, dist_b: dict) -> float:
    """Cosine-like similarity between two archetype distributions (0-1)."""
    keys = set(dist_a) | set(dist_b)
    dot = sum(dist_a.get(k, 0) * dist_b.get(k, 0) for k in keys)
    norm_a = sum(v ** 2 for v in dist_a.values()) ** 0.5
    norm_b = sum(v ** 2 for v in dist_b.values()) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return round(dot / (norm_a * norm_b), 3)
