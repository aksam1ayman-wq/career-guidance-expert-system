"""Forward chaining inference engine (independent of Flask).

Workflow
  1. receive the completed user profile
  2. convert answers into structured facts (working memory)
  3. load rules (derivation + recommendation)
  4. forward chain: fire derivation rules until no new fact can be asserted (fixed point)
  5. evaluate every recommendation rule against the facts: FULL, PARTIAL or NONE
  6. fire matched rules to assert career evidence
  7. compute compatibility scores (scoring.py)
  8. rank careers
  9. return the top 3 recommendations
 10. return a reasoning trace
"""
from .knowledge_base import (
    ASSESSED_SKILLS, INTERESTS, LIKERT3, WORK_STYLES, PRACTICAL_THEORY, ENVIRONMENTS, REMOTE_INTEREST, BALANCE,
    EDUCATION_LEVELS, EXPERIENCE_LEVELS, CATEGORIES, ACADEMIC_YEARS, PERSONALITY_QUESTIONS, get_careers,
)
from . import rules as rules_module
from . import scoring

PARTIAL_THRESHOLD = 0.5   # at least half of the conditions satisfied -> partial match
PARTIAL_FACTOR = 0.5      # a partial match counts half as much as a full match
NUMERIC_PERSONALITY = ("complex_problems", "learning_tech", "creative", "analytical", "people")
CATEGORICAL_PERSONALITY = {"work_style": WORK_STYLES, "practical_theory": PRACTICAL_THEORY}


# --------------------------------------------------------------------------- validation
def validate_profile(profile):
    """Return {field: message} for every missing or invalid mandatory answer (empty dict = valid)."""
    errors = {}
    profile = profile or {}

    def need(field, label):
        if not str(profile.get(field) or "").strip():
            errors[field] = "%s is required." % label

    need("full_name", "Full name")
    if profile.get("full_name") and len(str(profile["full_name"]).strip()) > 100:
        errors["full_name"] = "Full name must be 100 characters or fewer."
    age = profile.get("age")
    if age not in (None, ""):
        try:
            if not 14 <= int(age) <= 90:
                errors["age"] = "Age must be between 14 and 90."
        except (TypeError, ValueError):
            errors["age"] = "Age must be a whole number."
    if profile.get("education_level") not in EDUCATION_LEVELS:
        errors["education_level"] = "Please choose your education level."
    need("university_major", "University major")
    if profile.get("academic_year") not in ACADEMIC_YEARS:
        errors["academic_year"] = "Please choose your current academic year."
    if profile.get("experience_level") not in EXPERIENCE_LEVELS:
        errors["experience_level"] = "Please choose your experience level."
    skills = profile.get("skills") or {}
    for key, label in ASSESSED_SKILLS.items():
        try:
            if not 1 <= int(skills.get(key)) <= 5:
                raise ValueError
        except (TypeError, ValueError):
            errors["skill_" + key] = "Please rate your %s skill from 1 to 5." % label
    interests = profile.get("interests") or []
    if not interests:
        errors["interests"] = "Select at least one interest."
    elif any(i not in INTERESTS for i in interests):
        errors["interests"] = "One or more selected interests are not valid."
    personality = profile.get("personality") or {}
    for key, question, options in PERSONALITY_QUESTIONS:
        if personality.get(key) not in options:
            errors["personality_" + key] = "Please answer: %s" % question
    prefs = profile.get("preferences") or {}
    checks = (("environment", ENVIRONMENTS), ("remote", REMOTE_INTEREST), ("balance", BALANCE),
              ("continue_learning", LIKERT3))
    for key, options in checks:
        if prefs.get(key) not in options:
            errors["pref_" + key] = "Please answer this question."
    if prefs.get("category") not in CATEGORIES + ["none"]:
        errors["pref_category"] = "Please choose a preferred career category."
    return errors


# --------------------------------------------------------------------------- step 2: facts
def build_facts(profile):
    """Convert profile answers into facts. Unanswered or invalid answers are simply absent (never zero)."""
    facts = {}
    profile = profile or {}
    for key in ASSESSED_SKILLS:
        try:
            value = int((profile.get("skills") or {}).get(key))
            if 1 <= value <= 5:
                facts[key] = value
        except (TypeError, ValueError):
            pass
    selected = [i for i in (profile.get("interests") or []) if i in INTERESTS]
    facts["_interests_answered"] = bool(selected)
    for name in selected:
        facts["interest:" + name] = True
    personality = profile.get("personality") or {}
    for key in NUMERIC_PERSONALITY:
        if personality.get(key) in LIKERT3:
            facts[key] = LIKERT3[personality[key]][1]
    for key, options in CATEGORICAL_PERSONALITY.items():
        if personality.get(key) in options:
            facts[key] = personality[key]
    prefs = profile.get("preferences") or {}
    if prefs.get("environment") in ENVIRONMENTS:
        facts["environment"] = prefs["environment"]
    if prefs.get("remote") in REMOTE_INTEREST:
        facts["remote"] = prefs["remote"]
    if prefs.get("balance") in BALANCE:
        facts["balance"] = prefs["balance"]
    if prefs.get("category") in CATEGORIES:
        facts["category"] = prefs["category"]
    if prefs.get("continue_learning") in LIKERT3:
        facts["continue_learning"] = prefs["continue_learning"]
    if profile.get("education_level") in EDUCATION_LEVELS:
        facts["education_level"] = profile["education_level"]
    if profile.get("experience_level") in EXPERIENCE_LEVELS:
        facts["experience_level"] = profile["experience_level"]
    if str(profile.get("university_major") or "").strip():
        facts["university_major"] = str(profile["university_major"]).strip()
    return facts


# --------------------------------------------------------------------------- rule evaluation
def evaluate_condition(cond, facts):
    """Return True (met), False (not met) or None (the fact is unknown)."""
    value = facts.get(cond["fact"])
    if cond["type"] == "interest":
        if not facts.get("_interests_answered"):
            return None
        return bool(value)
    if value is None:
        return None
    op = cond["op"]
    if op == ">=":
        return value >= cond["value"]
    if op == "==":
        return value == cond["value"]
    if op == "in":
        return value in cond["value"]
    raise ValueError("unsupported operator %r" % op)


def evaluate_rule(rule, facts):
    """Evaluate a recommendation rule. Status: full / partial / none."""
    results = []
    for cond in rule["conditions"]:
        outcome = evaluate_condition(cond, facts)
        results.append({"condition": rules_module.describe_condition(cond), "fact": cond["fact"], "met": outcome is True,
                        "unknown": outcome is None})
    total = len(results) or 1
    met = sum(1 for r in results if r["met"])
    fraction = met / float(total)
    if met == len(results) and results:
        status, activation = "full", 1.0
    elif fraction >= PARTIAL_THRESHOLD:
        status, activation = "partial", PARTIAL_FACTOR * fraction
    else:
        status, activation = "none", 0.0
    return {"rule_id": rule["rule_id"], "career": rule["career"], "weight": rule["weight"], "status": status,
            "activation": round(activation, 4), "fraction": round(fraction, 4), "conditions": results,
            "description": rule["description"], "explanation": rule["explanation"]}


# --------------------------------------------------------------------------- forward chaining of derived facts
def _derive_value(drule, facts):
    values = [facts[s] for s in drule["sources"] if facts.get(s) is not None]
    if not values:
        return None
    if drule["method"] == "alias":
        value = values[0]
    else:
        value = int(sum(values) / float(len(values)) + 0.5)  # round half up
    bonus = drule.get("bonus_interest")
    if bonus and facts.get("interest:" + bonus):
        value += 1
    return max(1, min(5, value))


def forward_chain(facts, derivation_rules):
    """Fire derivation rules until a fixed point. Returns (working_memory, trace)."""
    memory = dict(facts)
    trace = []
    cycle = 0
    changed = True
    while changed:
        changed = False
        cycle += 1
        for drule in derivation_rules:
            target = drule["target"]
            if target in memory:
                continue
            value = _derive_value(drule, memory)
            if value is None:
                continue
            memory[target] = value
            changed = True
            trace.append({"cycle": cycle, "type": "derive", "rule": drule["id"], "asserted": target, "value": value,
                          "text": "%s fired: asserted %s = %s from %s" % (
                              drule["id"], target, value, ", ".join(drule["sources"]))})
    return memory, trace


# --------------------------------------------------------------------------- main entry point
def run_inference(profile, careers=None, rules=None, derivation_rules=None, top_n=3):
    """Run the full expert system on a profile dictionary and return a structured result."""
    careers = careers if careers is not None else get_careers()
    rules = rules if rules is not None else rules_module.get_rules()
    derivation_rules = derivation_rules if derivation_rules is not None else rules_module.get_derivation_rules()

    errors = validate_profile(profile)
    base_facts = build_facts(profile)
    trace = [{"type": "facts", "text": "Step 2: converted answers into %d structured facts." % len(
        [k for k in base_facts if not k.startswith("_")])},
        {"type": "load", "text": "Step 3: loaded %d careers, %d production rules and %d derivation rules." % (
            len(careers), len(rules), len(derivation_rules))}]
    memory, chain_trace = forward_chain(base_facts, derivation_rules)
    trace.extend(chain_trace)
    derived = {t["asserted"]: t["value"] for t in chain_trace}

    rule_results = [evaluate_rule(r, memory) for r in rules if r["career"] in careers]
    counts = {"full": 0, "partial": 0, "none": 0}
    for rr in rule_results:
        counts[rr["status"]] += 1
        if rr["status"] != "none":
            trace.append({"type": "rule", "rule": rr["rule_id"], "status": rr["status"], "career": rr["career"],
                          "text": "%s %s matched (%d%% of conditions): evidence for %s." % (
                              rr["rule_id"], rr["status"].upper(), round(rr["fraction"] * 100),
                              careers[rr["career"]]["name"])})
    trace.append({"type": "summary", "text": "Step 5: %d rules fully matched, %d partially matched, %d not matched." % (
        counts["full"], counts["partial"], counts["none"])})

    ranked = []
    for cid, career in careers.items():
        scored = scoring.score_career(career, memory, rule_results, rules)
        activated = [rr for rr in rule_results if rr["career"] == cid and rr["status"] != "none"]
        scored.update({"career_id": cid, "career": career, "label": scoring.label_for(scored["score"]),
                       "rules_activated": activated})
        ranked.append(scored)
    ranked.sort(key=lambda r: (-r["score"], -r["rule_evidence"], r["career"]["name"]))
    for position, item in enumerate(ranked, start=1):
        item["rank"] = position
    trace.append({"type": "rank", "text": "Step 8: ranked %d careers. Top: %s." % (
        len(ranked), ", ".join("%s (%.1f)" % (r["career"]["name"], r["score"]) for r in ranked[:top_n]))})

    top = ranked[:top_n]
    best = top[0]["score"] if top else 0.0
    low_confidence = best < scoring.LOW_CONFIDENCE_THRESHOLD
    message = None
    if errors:
        message = ("Your assessment is incomplete (%d unanswered or invalid answers). Results are based only on the "
                   "answers provided; complete every question for a reliable recommendation." % len(errors))
    elif low_confidence:
        message = ("No career is a strong match yet. Developing the skills listed under 'Skills to improve' or "
                   "revisiting your answers may help the system find a clearer match.")
    return {
        "valid": not errors, "errors": errors, "facts": {k: v for k, v in memory.items() if not k.startswith("_")},
        "derived_facts": derived, "rule_results": rule_results, "rule_counts": counts, "ranked": ranked,
        "top": top, "evaluated_careers": len(ranked), "low_confidence": low_confidence, "message": message,
        "trace": trace,
    }
