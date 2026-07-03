"""
Phase 5 & 6: Multi-Signal Matching + Predictive Ranking Engine.

We don't have labeled training data (no historical hire outcomes), so
instead of a trained LightGBM/XGBoost ranker we use a transparent,
tunable weighted-sum formula over multiple fit signals. This is both
more honest for a hackathon demo (no fake "trained model") and fully
explainable, which feeds directly into Phase 7.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.archetype import classify_archetype, archetype_similarity
from backend.skill_graph import overall_hidden_gem_score, hidden_gem_report

WEIGHTS = {
    "semantic_fit": 0.20,
    "skill_fit": 0.20,
    "goal_fit": 0.10,
    "credibility_fit": 0.15,
    "growth_fit": 0.15,
    "intent_fit": 0.10,
    "archetype_fit": 0.05,
    "hidden_gem_score": 0.05,
}


def semantic_fit(job_text: str, candidate_text: str) -> float:
    """TF-IDF cosine similarity between the full JD and full resume text.
    Stands in for an embedding-model similarity without requiring a
    network call to download model weights."""
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform([job_text, candidate_text])
        sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return round(float(sim) * 100, 1)
    except ValueError:
        return 0.0


def skill_fit(must_have: list, nice_to_have: list, candidate_skills: dict) -> float:
    if not must_have and not nice_to_have:
        return 100.0
    must_hit = sum(1 for s in must_have if s in candidate_skills)
    nice_hit = sum(1 for s in nice_to_have if s in candidate_skills)
    must_score = (must_hit / len(must_have)) if must_have else 1.0
    nice_score = (nice_hit / len(nice_to_have)) if nice_to_have else 1.0
    # must-haves count for 80% of the skill score, nice-to-haves 20%
    return round((0.8 * must_score + 0.2 * nice_score) * 100, 1)


def goal_fit(goals: list, candidate_text: str) -> float:
    if not goals:
        return 70.0  # neutral default when JD has no explicit goals
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        goal_text = " ".join(goals)
        matrix = vectorizer.fit_transform([goal_text, candidate_text])
        sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return round(float(sim) * 100, 1)
    except ValueError:
        return 70.0


def credibility_fit(must_have: list, credibility: dict) -> float:
    if not must_have:
        return 80.0
    relevant = [credibility[s] for s in must_have if s in credibility]
    if not relevant:
        return 30.0  # claims skill isn't even detected with evidence
    return round(sum(relevant) / len(relevant), 1)


def growth_fit(trajectory: dict) -> float:
    return float(trajectory.get("growth_velocity", 50))


def intent_fit(job_switch_intent: int) -> float:
    return float(job_switch_intent)


def match_candidate(job_intel: dict, candidate_intel: dict, job_text: str) -> dict:
    """Compute every fit signal for a single (job, candidate) pair,
    combine into a final predictive score, and return the full
    breakdown for the explainability layer."""
    candidate_text = candidate_intel["resume_text"]
    candidate_skills = candidate_intel["skills"]
    must_have = job_intel["must_have_skills"]
    nice_have = job_intel["nice_to_have_skills"]

    job_archetype = classify_archetype(job_text)
    candidate_archetype = classify_archetype(candidate_text)

    signals = {
        "semantic_fit": semantic_fit(job_text, candidate_text),
        "skill_fit": skill_fit(must_have, nice_have, candidate_skills),
        "goal_fit": goal_fit(job_intel["business_goals"], candidate_text),
        "credibility_fit": credibility_fit(must_have, candidate_intel["skill_credibility"]),
        "growth_fit": growth_fit(candidate_intel["trajectory"]),
        "intent_fit": intent_fit(candidate_intel["job_switch_intent"]),
        "archetype_fit": round(archetype_similarity(job_archetype, candidate_archetype) * 100, 1),
        "hidden_gem_score": overall_hidden_gem_score(must_have, list(candidate_skills.keys())),
    }

    final_score = round(sum(signals[k] * WEIGHTS[k] for k in WEIGHTS), 1)

    return {
        "name": candidate_intel["name"],
        "final_score": final_score,
        "signals": signals,
        "candidate_archetype": candidate_archetype,
        "missing_skills": [s for s in must_have if s not in candidate_skills],
        "hidden_gem_report": hidden_gem_report(must_have, list(candidate_skills.keys())),
    }


def rank_candidates(job_intel: dict, candidates_intel: list, job_text: str) -> list:
    results = [match_candidate(job_intel, c, job_text) for c in candidates_intel]
    results.sort(key=lambda r: r["final_score"], reverse=True)
    for i, r in enumerate(results, start=1):
        r["rank"] = i
    return results
