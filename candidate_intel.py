"""
Phase 2: Candidate Intelligence Engine
Turns a raw resume/profile into a richer representation:
  - Skill confidence (not binary presence)
  - Evidence-based credibility per skill
  - Career trajectory / growth velocity
  - Behavioral job-switch intent score
"""
import re
from backend.taxonomy import find_skills_in_text, SENIORITY_ORDER

EVIDENCE_MARKERS = [
    "project", "built", "shipped", "deployed", "production", "led",
    "implemented", "developed", "designed", "launched", "owned",
]

# How many times a skill is mentioned maps (roughly) to confidence.
def _confidence_for_mentions(count: int) -> float:
    return round(min(1.0, 0.55 + 0.15 * count), 2)


def extract_skills_with_confidence(resume_text: str) -> dict:
    skills = find_skills_in_text(resume_text)
    lowered = resume_text.lower()
    confidences = {}
    for skill in skills:
        count = lowered.count(skill.lower())
        confidences[skill] = _confidence_for_mentions(count)
    return confidences


def evidence_credibility(resume_text: str, skills: list) -> dict:
    """For each claimed skill, look at a window of text around each
    mention and check for evidence markers (project/built/deployed/etc)."""
    credibility = {}
    text = resume_text
    lowered = text.lower()
    for skill in skills:
        skill_lower = skill.lower()
        idx = lowered.find(skill_lower)
        evidence_hits = 0
        total_windows = 0
        while idx != -1:
            total_windows += 1
            window = lowered[max(0, idx - 120): idx + 120]
            if any(marker in window for marker in EVIDENCE_MARKERS):
                evidence_hits += 1
            idx = lowered.find(skill_lower, idx + 1)
        if total_windows == 0:
            credibility[skill] = 40
        else:
            ratio = evidence_hits / total_windows
            credibility[skill] = round(40 + ratio * 60)  # 40-100 scale
    return credibility


def trajectory_score(titles: list) -> dict:
    """Estimate growth velocity from an ordered list of past job titles."""
    if not titles:
        return {"growth_velocity": 50, "levels_climbed": 0}

    def level_of(title: str) -> int:
        title_low = title.lower()
        for i, level in enumerate(SENIORITY_ORDER):
            if level.lower() in title_low:
                return i
        return 1  # default to "Engineer"-ish level if unrecognized

    levels = [level_of(t) for t in titles]
    climbed = max(0, levels[-1] - levels[0])
    # More levels climbed across fewer roles = faster growth.
    velocity = round(min(100, 40 + climbed * 15 + (5 if len(titles) <= 3 and climbed > 0 else 0)))
    return {"growth_velocity": velocity, "levels_climbed": climbed}


def intent_score(profile_updated_days_ago: int, applied_recently: bool, recruiter_activity: bool) -> int:
    score = 20
    if profile_updated_days_ago is not None:
        if profile_updated_days_ago <= 7:
            score += 40
        elif profile_updated_days_ago <= 30:
            score += 25
        elif profile_updated_days_ago <= 90:
            score += 10
    if applied_recently:
        score += 25
    if recruiter_activity:
        score += 15
    return min(100, score)


def analyze_candidate(name: str, resume_text: str, titles: list, signals: dict) -> dict:
    """Full Phase 2 pipeline: raw resume -> Candidate Intelligence dict."""
    skill_confidence = extract_skills_with_confidence(resume_text)
    credibility = evidence_credibility(resume_text, list(skill_confidence.keys()))
    trajectory = trajectory_score(titles)
    intent = intent_score(
        signals.get("profile_updated_days_ago", 999),
        signals.get("applied_recently", False),
        signals.get("recruiter_activity", False),
    )

    return {
        "name": name,
        "skills": skill_confidence,
        "skill_credibility": credibility,
        "trajectory": trajectory,
        "job_switch_intent": intent,
        "resume_text": resume_text,
    }
