"""
Phase 1: Job Intent Engine
Assumes the JD is noisy. Extracts the "Job DNA":
  - Role Archetype distribution
  - Must-have vs nice-to-have skills
  - Business goals
  - Hidden hiring intent distribution
"""
import re
from backend.taxonomy import (
    find_skills_in_text, keyword_score, normalize,
    ROLE_ARCHETYPE_KEYWORDS, HIDDEN_INTENT_KEYWORDS,
)

MUST_HAVE_MARKERS = [
    "must have", "required", "requirement", "need experience in",
    "need experience", "you must", "minimum qualification", "required skills",
]
NICE_TO_HAVE_MARKERS = [
    "nice to have", "bonus", "preferred", "a plus", "good to have", "optional",
]
GOAL_VERBS = [
    "build", "deploy", "design", "scale", "improve", "launch", "own",
    "lead", "create", "optimize", "migrate", "automate", "ship",
]


def _split_sections(text: str) -> dict:
    """Very lightweight section splitter: bucket lines under whichever
    marker (must-have / nice-to-have / neither) most recently appeared.
    Handles both 'Required:' as its own header line AND markers inline
    with content on the same line (e.g. 'Required: Python, RAG, AWS')."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    sections = {"must": [], "nice": [], "other": []}
    current = "other"
    for line in lines:
        low = line.lower()
        matched_marker = None
        bucket = None
        for m in MUST_HAVE_MARKERS:
            if m in low:
                matched_marker, bucket = m, "must"
                break
        if not matched_marker:
            for m in NICE_TO_HAVE_MARKERS:
                if m in low:
                    matched_marker, bucket = m, "nice"
                    break

        if matched_marker:
            current = bucket
            idx = low.find(matched_marker)
            remainder = line[idx + len(matched_marker):].lstrip(" :-\u2013")
            if remainder:
                sections[bucket].append(remainder)
            continue

        sections[current].append(line)
    return sections


def extract_skills(text: str) -> dict:
    """Split all mentioned taxonomy skills into must-have / nice-to-have buckets."""
    sections = _split_sections(text)
    must_text = " ".join(sections["must"]) or text
    nice_text = " ".join(sections["nice"])
    other_text = " ".join(sections["other"])

    must_skills = set(find_skills_in_text(must_text))
    nice_skills = set(find_skills_in_text(nice_text))
    other_skills = set(find_skills_in_text(other_text))

    # Anything mentioned outside an explicit "nice to have" section is
    # treated as a must-have by default (JDs rarely label things clearly).
    must_skills |= (other_skills - nice_skills)
    nice_skills -= must_skills

    return {
        "must_have": sorted(must_skills),
        "nice_to_have": sorted(nice_skills),
    }


def classify_role_archetype(text: str) -> dict:
    scores = {role: keyword_score(text, kws) + 0.01 for role, kws in ROLE_ARCHETYPE_KEYWORDS.items()}
    return normalize(scores)


def extract_business_goals(text: str) -> list:
    """Pull out lines that read like outcome statements (start with an action verb)."""
    goals = []
    for line in text.splitlines():
        line = line.strip().strip("-•*").strip()
        if not line:
            continue
        first_word = re.split(r"\s+", line)[0].lower().strip(".:,")
        if first_word in GOAL_VERBS and len(line.split()) <= 20:
            goals.append(line)
    return goals


def compute_hidden_intent(text: str) -> dict:
    scores = {intent: keyword_score(text, kws) + 0.01 for intent, kws in HIDDEN_INTENT_KEYWORDS.items()}
    return normalize(scores)


def analyze_job(job_description: str) -> dict:
    """Full Phase 1 pipeline: raw JD text -> Job Intelligence dict ("Job DNA")."""
    skills = extract_skills(job_description)
    role_archetype = classify_role_archetype(job_description)
    goals = extract_business_goals(job_description)
    hidden_intent = compute_hidden_intent(job_description)

    return {
        "role_archetype": role_archetype,
        "must_have_skills": skills["must_have"],
        "nice_to_have_skills": skills["nice_to_have"],
        "business_goals": goals,
        "hidden_hiring_intent": hidden_intent,
    }
