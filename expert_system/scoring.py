"""Weighted compatibility scoring.

Formula (documented, deterministic, testable)
---------------------------------------------
Each career gets five component ratios, every one normalised to the range 0..1:

    technical    (weight 40)  = 0.65 * skill_compatibility + 0.35 * rule_evidence
    interests    (weight 25)  = matched related interests / total related interests
    personality  (weight 15)  = mean closeness to the career's personality profile
    education    (weight 10)  = 0.60 * major match + 0.25 * education level + 0.15 * experience
    work prefs   (weight 10)  = mean of category, environment and technical/creative balance matches

    skill_compatibility = mean over the career's REQUIRED skills only of  clamp((level - 1) / (minimum - 1), 0, 1)
                          (a Beginner rating earns 0, reaching the minimum level earns 1; unrelated skills earn nothing)
    rule_evidence       = clamp(sum(rule_weight * activation) / (0.5 * total_rule_weight_for_career), 0, 1)
                          activation = 1.0 for a fully matched rule, 0.5 * matched_fraction for a partially matched rule

    final score = 100 * sum(weight_i * ratio_i) / sum(weight_i)     over components that could be evaluated

Missing data: a component whose inputs are unanswered is excluded (ratio None) and the remaining weights are
renormalised, so unanswered questions never count as zero. The denominator is never zero: if nothing can be evaluated
the score is 0 and the career is flagged as having insufficient data. Scores are clamped to 0..100.

Scores are heuristic compatibility indicators produced by rules. They are NOT scientifically validated probabilities of
career success.
"""
from .knowledge_base import (
    INTEREST_ALIASES, EDUCATION_LEVELS, EXPERIENCE_LEVELS, CATEGORIES,
)

WEIGHTS = {"technical": 40, "interests": 25, "personality": 15, "education": 10, "preferences": 10}
SKILL_SHARE = 0.65
RULE_SHARE = 0.35
LOW_CONFIDENCE_THRESHOLD = 45.0
STRONG_THRESHOLD = 65.0


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def level_ratio(value, minimum):
    """Closeness of a 1..5 level to a minimum level; Beginner (1) earns 0. Division by zero safe."""
    if value is None:
        return None
    if minimum <= 1:
        return 1.0
    return clamp((value - 1) / float(minimum - 1))


def skill_compatibility(career, facts):
    """Mean ratio over required skills that were answered. Returns (ratio|None, details)."""
    ratios, details = [], []
    for skill in career.get("required_skills", []):
        minimum = career.get("min_skill_levels", {}).get(skill, 3)
        value = facts.get(skill)
        ratio = level_ratio(value, minimum)
        details.append({"skill": skill, "value": value, "minimum": minimum, "ratio": ratio,
                        "met": value is not None and value >= minimum})
        if ratio is not None:
            ratios.append(ratio)
    return (sum(ratios) / len(ratios) if ratios else None), details


def rule_evidence(career_id, rule_results, all_rules):
    """Normalised evidence from activated rules for one career."""
    total = sum(r["weight"] for r in all_rules if r["career"] == career_id)
    if total <= 0:
        return 0.0
    gained = sum(r["weight"] * r["activation"] for r in rule_results if r["career"] == career_id)
    return clamp(gained / (0.5 * total))


def interest_compatibility(career, facts):
    related = career.get("related_interests", [])
    if not related or not facts.get("_interests_answered"):
        return None, []
    matched = []
    for name in related:
        options = INTEREST_ALIASES.get(name, [name])
        if any(facts.get("interest:" + o) for o in options):
            matched.append(name)
    return len(matched) / float(len(related)), matched


def personality_compatibility(career, facts):
    prefs = career.get("personality", {})
    ratios, details = [], []
    for key, target in prefs.items():
        value = facts.get(key)
        if value is None:
            continue
        if isinstance(target, list):
            ok = value in target
            ratio = 1.0 if ok else 0.0
        else:
            ratio = level_ratio(value, target)
            ok = value >= target
        ratios.append(ratio)
        details.append({"trait": key, "value": value, "target": target, "met": ok})
    return (sum(ratios) / len(ratios) if ratios else None), details


def education_compatibility(career, facts):
    major = (facts.get("university_major") or "").lower()
    parts = []
    if major:
        parts.append((0.60, 1.0 if any(k in major for k in career.get("majors", [])) else 0.0))
    level = EDUCATION_LEVELS.get(facts.get("education_level"))
    if level:
        parts.append((0.25, level[1]))
    exp = EXPERIENCE_LEVELS.get(facts.get("experience_level"))
    if exp:
        parts.append((0.15, exp[1]))
    total_w = sum(w for w, _ in parts)
    if total_w == 0:
        return None
    return sum(w * r for w, r in parts) / total_w


def preference_compatibility(career, facts):
    ratios = []
    cat = facts.get("category")
    if cat and cat in CATEGORIES:  # "No preference" is excluded rather than counted
        ratios.append(1.0 if cat == career.get("category") else 0.0)
    env = facts.get("environment")
    if env:
        if env in career.get("environments", []):
            ratios.append(1.0)
        elif facts.get("remote") == "yes" and career.get("remote_friendly") and env == "remote":
            ratios.append(0.5)
        else:
            ratios.append(0.0)
    bal = facts.get("balance")
    if bal:
        target = career.get("balance", "balanced")
        if bal == target:
            ratios.append(1.0)
        elif "balanced" in (bal, target):
            ratios.append(0.5)
        else:
            ratios.append(0.0)
    return sum(ratios) / len(ratios) if ratios else None


def combine(ratios):
    """Combine component ratios (dict name -> ratio|None) into a bounded 0..100 score."""
    num = den = 0.0
    for name, weight in WEIGHTS.items():
        r = ratios.get(name)
        if r is None:
            continue
        num += weight * clamp(r)
        den += weight
    if den == 0:
        return 0.0
    return round(max(0.0, min(100.0, 100.0 * num / den)), 1)


def score_career(career, facts, rule_results, all_rules):
    skill_ratio, skill_details = skill_compatibility(career, facts)
    evidence = rule_evidence(career["id"], rule_results, all_rules)
    if skill_ratio is None:
        technical = None
    else:
        technical = SKILL_SHARE * skill_ratio + RULE_SHARE * evidence
    interest_ratio, matched_interests = interest_compatibility(career, facts)
    personality_ratio, personality_details = personality_compatibility(career, facts)
    ratios = {
        "technical": technical,
        "interests": interest_ratio,
        "personality": personality_ratio,
        "education": education_compatibility(career, facts),
        "preferences": preference_compatibility(career, facts),
    }
    components = {}
    for name, weight in WEIGHTS.items():
        r = ratios[name]
        components[name] = {"weight": weight, "ratio": None if r is None else round(r, 4),
                            "points": None if r is None else round(weight * clamp(r), 2)}
    return {
        "score": combine(ratios), "components": components, "skill_ratio": skill_ratio, "rule_evidence": round(evidence, 4),
        "skill_details": skill_details, "matched_interests": matched_interests, "personality_details": personality_details,
        "insufficient_data": all(v is None for v in ratios.values()),
    }


def label_for(score):
    if score >= STRONG_THRESHOLD:
        return "Strong match"
    if score >= LOW_CONFIDENCE_THRESHOLD:
        return "Moderate match"
    return "Weak match"
