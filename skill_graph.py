"""
Phase 3: Skill Graph Engine — the hidden-gem detector.
A candidate may lack a required skill on paper but have enough
adjacent/related skills that they're likely to pick it up fast.
"""
from backend.taxonomy import SKILL_GRAPH


def hidden_gem_potential(missing_skill: str, candidate_skills: list) -> int:
    """0-100 score estimating how likely the candidate could cover
    `missing_skill` based on adjacent skills they already have."""
    related = set(SKILL_GRAPH.get(missing_skill, []))
    if not related:
        return 0
    overlap = related.intersection(set(candidate_skills))
    if not overlap:
        return 0
    return round(100 * len(overlap) / len(related))


def hidden_gem_report(must_have_skills: list, candidate_skills: list) -> dict:
    """For every required skill the candidate is missing, compute a
    potential score. Returns {skill: potential} only for missing skills
    that have non-zero potential (i.e. genuine hidden-gem candidates)."""
    candidate_skill_set = set(candidate_skills)
    missing = [s for s in must_have_skills if s not in candidate_skill_set]
    report = {}
    for skill in missing:
        potential = hidden_gem_potential(skill, candidate_skills)
        if potential > 0:
            report[skill] = potential
    return report


def overall_hidden_gem_score(must_have_skills: list, candidate_skills: list) -> float:
    report = hidden_gem_report(must_have_skills, candidate_skills)
    if not must_have_skills:
        return 0.0
    return round(sum(report.values()) / (100 * len(must_have_skills)) * 100, 1)
