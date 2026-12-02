"""Explanation facility: every sentence is built from actual inference results (no canned reasoning)."""
from .knowledge_base import skill_label, SKILL_LEVELS


def _join(items):
    items = list(items)
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def explain_recommendation(item):
    """Build the explanation dictionary for one ranked career result (an element of result['ranked'])."""
    career = item["career"]
    matching_skills = [skill_label(d["skill"]) for d in item["skill_details"] if d["met"]]
    improve = []
    for d in item["skill_details"]:
        if not d["met"]:
            tip = career.get("learning_recommendations", {}).get(d["skill"], "")
            improve.append({"skill": skill_label(d["skill"]), "current": d["value"], "needed": d["minimum"],
                            "current_label": SKILL_LEVELS.get(d["value"], "Not answered"),
                            "needed_label": SKILL_LEVELS.get(d["minimum"], ""), "tip": tip})
    full = [r for r in item["rules_activated"] if r["status"] == "full"]
    partial = [r for r in item["rules_activated"] if r["status"] == "partial"]
    unmet = []
    for r in item["rules_activated"]:
        for c in r["conditions"]:
            if not c["met"]:
                unmet.append({"rule_id": r["rule_id"], "condition": c["condition"]})
    # Rules that did not activate at all still show which requirements were missed.
    interests = item["matched_interests"]

    parts = []
    if matching_skills:
        parts.append("you meet the required level for %s" % _join(matching_skills))
    if interests:
        parts.append("your interests include %s" % _join(interests))
    if full:
        parts.append("%d production rule%s fully matched (%s)" % (
            len(full), "" if len(full) == 1 else "s", ", ".join(r["rule_id"] for r in full)))
    elif partial:
        parts.append("%d rule%s partially matched (%s)" % (
            len(partial), "" if len(partial) == 1 else "s", ", ".join(r["rule_id"] for r in partial)))
    if parts:
        why = "Your profile matches %s because %s." % (career["name"], _join(parts))
    else:
        why = ("%s scored %.1f%% on the available evidence, but no required skill level, interest or rule was met yet." %
               (career["name"], item["score"]))
    return {
        "career_id": item["career_id"], "career": career["name"], "score": item["score"], "label": item["label"],
        "why": why,
        "matching_skills": matching_skills,
        "matching_interests": interests,
        "matched_rules": [{"rule_id": r["rule_id"], "status": r["status"], "explanation": r["explanation"]} for r in item["rules_activated"]],
        "unmet_requirements": unmet,
        "skills_to_improve": improve,
        "next_level_topics": career.get("growth_skills", []),
        "components": item["components"],
    }
