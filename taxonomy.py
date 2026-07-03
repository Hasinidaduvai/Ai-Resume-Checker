"""
Loads the skill taxonomy / adjacency graph / archetype keyword banks
from data/skill_graph.json and exposes them as importable constants.
"""
import json
import os
import re

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "skill_graph.json")

with open(_DATA_PATH, "r") as f:
    _DATA = json.load(f)

SKILLS: list[str] = _DATA["skills"]
SKILL_GRAPH: dict[str, list[str]] = _DATA["graph"]
ARCHETYPE_KEYWORDS: dict[str, list[str]] = _DATA["archetype_keywords"]
ROLE_ARCHETYPE_KEYWORDS: dict[str, list[str]] = _DATA["role_archetype_keywords"]
HIDDEN_INTENT_KEYWORDS: dict[str, list[str]] = _DATA["hidden_intent_keywords"]
SENIORITY_ORDER: list[str] = _DATA["seniority_order"]

# Pre-build case-insensitive regex patterns for each known skill so we
# don't get false positives from substrings (e.g. "R" matching inside "Ranger").
_SKILL_PATTERNS = {
    skill: re.compile(r"(?<![A-Za-z0-9])" + re.escape(skill).replace(r"\ ", r"[\s\-]?") + r"(?![A-Za-z0-9])", re.IGNORECASE)
    for skill in SKILLS
}


def find_skills_in_text(text: str) -> list[str]:
    """Return the list of known taxonomy skills that appear in the given text."""
    found = []
    for skill, pattern in _SKILL_PATTERNS.items():
        if pattern.search(text):
            found.append(skill)
    return found


def keyword_score(text: str, keywords: list[str]) -> int:
    """Count (case-insensitive) how many of the given keywords occur in text."""
    lowered = text.lower()
    return sum(lowered.count(kw.lower()) for kw in keywords)


def normalize(scores: dict[str, float]) -> dict[str, float]:
    """Normalize a dict of non-negative scores so the values sum to 1.0 (percentages)."""
    total = sum(scores.values())
    if total <= 0:
        n = len(scores) or 1
        return {k: round(1 / n, 3) for k in scores}
    return {k: round(v / total, 3) for k, v in scores.items()}
