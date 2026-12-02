"""IF-THEN production rules.

Two rule families are defined here as reusable data structures (no duplicated if-statements):

* DERIVATION_RULES - intermediate rules that *assert new facts* (e.g. Logical Thinking) from existing facts.
  The forward chaining loop fires them repeatedly until no new fact can be added.
* RECOMMENDATION_RULES - IF <conditions> THEN Recommend <career>. Each has an ID, target career,
  conditions, description, human-readable explanation and weight (importance 1-10).

Condition schema: {"type": "skill|interest|personality|preference", "fact": str, "op": ">=|==|in", "value": ...}
"""
from .knowledge_base import skill_label, ASSESSED_SKILLS

# --------------------------------------------------------------------------- condition builders


def sk(fact, minimum):
    """Skill condition: skill level >= minimum."""
    return {"type": "skill", "fact": fact, "op": ">=", "value": minimum}


def it(name):
    """Interest condition: the interest was selected."""
    return {"type": "interest", "fact": "interest:" + name, "op": "==", "value": True}


def pe(fact, op, value):
    """Personality condition."""
    return {"type": "personality", "fact": fact, "op": op, "value": value}


def pr(fact, op, value):
    """Work / career preference condition."""
    return {"type": "preference", "fact": fact, "op": op, "value": value}


def describe_condition(cond):
    """Human-readable text for a condition."""
    fact, op, value = cond["fact"], cond["op"], cond["value"]
    if cond["type"] == "interest":
        return "Interest in %s is selected" % fact.split(":", 1)[1]
    if op == ">=":
        return "%s >= %s" % (_fact_label(fact), value)
    if op == "in":
        return "%s is one of: %s" % (_fact_label(fact), ", ".join(value))
    return "%s = %s" % (_fact_label(fact), value)


def _fact_label(fact):
    labels = {
        "complex_problems": "Enjoys complex problems", "work_style": "Work style", "learning_tech": "Learning new technology",
        "creative": "Creative activities", "analytical": "Analytical tasks", "people": "Communicating with people",
        "practical_theory": "Practical/theoretical preference", "environment": "Preferred environment",
        "category": "Preferred category", "remote": "Interest in remote work", "continue_learning": "Willingness to keep learning",
        "balance": "Technical/creative balance",
    }
    return labels.get(fact) or skill_label(fact)


# --------------------------------------------------------------------------- derivation rules
# method: avg (rounded half-up over available sources), alias (copy). bonus_interest adds +1 when selected.
DERIVATION_RULES = [
    {"id": "D1", "target": "logical_thinking", "method": "avg", "sources": ["mathematics", "complex_problems", "analytical"],
     "description": "Logical Thinking is estimated from Mathematics, enjoyment of complex problems and analytical preference."},
    {"id": "D2", "target": "problem_solving", "method": "avg", "sources": ["complex_problems", "analytical"],
     "bonus_interest": "Problem Solving",
     "description": "Problem Solving is estimated from enjoyment of complex problems and analytical preference (+1 if the Problem Solving interest is selected)."},
    {"id": "D3", "target": "creativity", "method": "avg", "sources": ["creative"], "bonus_interest": "Graphic Design",
     "description": "Creativity comes from enjoyment of creative activities (+1 if Graphic Design interest is selected)."},
    {"id": "D4", "target": "analytical_thinking", "method": "alias", "sources": ["analytical"],
     "description": "Analytical Thinking equals the preference for analytical tasks."},
    {"id": "D5", "target": "hardware_knowledge", "method": "avg", "sources": ["networking", "linux"],
     "description": "Hardware Knowledge is approximated from Networking and Linux skill (no direct question is asked)."},
    {"id": "D6", "target": "marketing", "method": "avg", "sources": ["communication", "creativity"], "bonus_interest": "Marketing",
     "description": "Marketing skill is estimated from Communication and the derived Creativity fact (+1 if Marketing interest is selected)."},
]

# --------------------------------------------------------------------------- recommendation rules


def _rule(rule_id, career, conditions, weight, description, explanation, category):
    return {"rule_id": rule_id, "career": career, "conditions": conditions, "weight": weight,
            "description": description, "explanation": explanation, "category": category}


RECOMMENDATION_RULES = [
    # --- core skill rules (R1-R10) ---
    _rule("R1", "C1", [sk("programming", 4), sk("logical_thinking", 4)], 9, "Strong programming and logical thinking indicate a Software Developer.",
          "You show advanced programming skill together with strong logical thinking.", "Skills"),
    _rule("R2", "C2", [sk("statistics", 4), sk("data_analysis", 4)], 9, "Strong statistics and data analysis indicate a Data Analyst.",
          "You combine advanced statistics with advanced data analysis skills.", "Skills"),
    _rule("R3", "C3", [sk("networking", 4), sk("cybersecurity", 3), it("Cybersecurity")], 9,
          "Networking, cybersecurity skill and cybersecurity interest indicate a Cybersecurity Specialist.",
          "You have strong networking skills, solid cybersecurity knowledge and a stated interest in security.", "Skills"),
    _rule("R4", "C4", [sk("programming", 4), sk("mathematics", 4), it("Artificial Intelligence")], 9,
          "Programming, mathematics and AI interest indicate an AI Engineer.",
          "You pair advanced programming and mathematics with a genuine interest in artificial intelligence.", "Skills"),
    _rule("R5", "C5", [sk("graphic_design", 4), sk("uiux_design", 4)], 9, "Strong graphic and UI/UX design indicate a UI/UX Designer.",
          "You have advanced graphic design and UI/UX design skills.", "Skills"),
    _rule("R6", "C6", [sk("networking", 4), sk("linux", 3)], 8, "Networking and Linux skills indicate a Network Engineer.",
          "You have advanced networking skill plus working Linux knowledge.", "Skills"),
    _rule("R7", "C7", [sk("communication", 4), it("Marketing")], 8, "Communication skill and marketing interest indicate a Digital Marketer.",
          "You communicate well and are interested in marketing.", "Skills"),
    _rule("R8", "C8", [sk("business_analysis", 4), sk("data_analysis", 3)], 8, "Business analysis and data analysis skills indicate a Business Analyst.",
          "You have advanced business analysis skill backed by data analysis ability.", "Skills"),
    _rule("R9", "C9", [sk("programming", 4), it("Mobile Applications")], 9, "Programming skill and mobile interest indicate a Mobile App Developer.",
          "You can program well and want to build mobile applications.", "Skills"),
    _rule("R10", "C10", [sk("networking", 4), sk("linux", 4), sk("cloud_computing", 3)], 9,
          "Networking, Linux and cloud skills indicate a Cloud Engineer.",
          "You have advanced networking and Linux skills and working cloud knowledge.", "Skills"),
    # --- interest combination rules ---
    _rule("R11", "C1", [sk("programming", 3), it("Software Development"), sk("database_management", 3)], 6,
          "Programming, database skill and software interest indicate a Software Developer.",
          "You like software development and have programming and database foundations.", "Interests"),
    _rule("R12", "C2", [it("Data Science"), sk("mathematics", 3), sk("data_analysis", 3)], 6,
          "Data science interest with maths and data analysis indicates a Data Analyst.",
          "You are drawn to data science and have the maths and analysis base for it.", "Interests"),
    _rule("R13", "C3", [it("Cybersecurity"), it("Networking"), sk("linux", 3)], 6,
          "Security and networking interests with Linux skill indicate a Cybersecurity Specialist.",
          "You are interested in both security and networking and know Linux.", "Interests"),
    _rule("R14", "C4", [it("Artificial Intelligence"), it("Data Science"), sk("statistics", 3)], 6,
          "AI and data science interests with statistics indicate an AI Engineer.",
          "You are interested in AI and data science and have a statistics foundation.", "Interests"),
    _rule("R15", "C5", [it("Graphic Design"), sk("creativity", 4), sk("uiux_design", 3)], 6,
          "Design interest, creativity and UI/UX skill indicate a UI/UX Designer.",
          "You enjoy design, are creative and have UI/UX skills.", "Interests"),
    _rule("R16", "C10", [it("Cloud Computing"), sk("cloud_computing", 4), sk("linux", 3)], 7,
          "Cloud interest with cloud and Linux skills indicates a Cloud Engineer.",
          "You are interested in cloud computing and have advanced cloud and working Linux skills.", "Interests"),
    # --- personality rules ---
    _rule("R17", "C1", [sk("problem_solving", 4), sk("logical_thinking", 4), pe("learning_tech", ">=", 5)], 5,
          "Problem solving, logic and eagerness to learn technology suit a Software Developer.",
          "Your problem solving, logical thinking and comfort with new technology fit software work.", "Personality"),
    _rule("R18", "C2", [sk("analytical_thinking", 5), pe("practical_theory", "in", ["theoretical", "balanced"]), sk("statistics", 3)], 5,
          "Analytical preference with theory-friendly work style suits a Data Analyst.",
          "You prefer analytical tasks and are comfortable with theory, which suits data analysis.", "Personality"),
    _rule("R19", "C3", [sk("problem_solving", 4), sk("analytical_thinking", 4), pe("learning_tech", ">=", 5)], 5,
          "Investigative, analytical and fast-learning traits suit a Cybersecurity Specialist.",
          "Security work rewards problem solving, analysis and constant learning, which you show.", "Personality"),
    _rule("R20", "C5", [sk("creativity", 4), sk("communication", 3), pe("people", ">=", 3)], 5,
          "Creativity and people skills suit a UI/UX Designer.",
          "You are creative and comfortable communicating with people, which helps in user-centred design.", "Personality"),
    _rule("R21", "C7", [sk("creativity", 4), sk("communication", 4), pe("people", ">=", 5)], 6,
          "Creative, communicative and people-oriented traits suit a Digital Marketer.",
          "You are creative and enjoy communicating with people, which suits marketing.", "Personality"),
    _rule("R22", "C8", [sk("communication", 4), sk("analytical_thinking", 4), pe("work_style", "in", ["team", "balanced"])], 5,
          "Communication, analysis and teamwork suit a Business Analyst.",
          "You communicate well, think analytically and like working with others.", "Personality"),
    # --- work preference rules ---
    _rule("R23", "C1", [pr("remote", "==", "yes"), sk("programming", 3)], 3,
          "Remote work interest with programming skill fits Software Developer roles.",
          "You want remote work and software development has many remote roles.", "Work preferences"),
    _rule("R24", "C4", [pe("practical_theory", "==", "theoretical"), sk("mathematics", 4), sk("statistics", 3)], 5,
          "Theoretical, maths-driven preference suits an AI Engineer.",
          "You prefer theoretical work and have strong maths, which suits AI research and engineering.", "Work preferences"),
    _rule("R25", "C6", [pe("practical_theory", "==", "practical"), sk("networking", 3), sk("hardware_knowledge", 3)], 4,
          "Hands-on preference with networking and hardware knowledge suits a Network Engineer.",
          "You prefer practical work and have hardware and networking knowledge.", "Work preferences"),
    _rule("R26", "C10", [pr("remote", "==", "yes"), sk("cloud_computing", 3), sk("programming", 3)], 4,
          "Remote interest with cloud and programming skill fits a Cloud Engineer.",
          "You want remote work and cloud roles are often remote with automation duties.", "Work preferences"),
    _rule("R27", "C9", [pr("balance", "in", ["balanced", "creative"]), sk("programming", 3), sk("uiux_design", 2)], 4,
          "A balance of creative and technical tasks suits a Mobile App Developer.",
          "You want a mix of creative and technical work, which mobile development offers.", "Work preferences"),
    _rule("R28", "C7", [pr("balance", "==", "creative"), sk("communication", 3), pr("category", "==", "Marketing & Business")], 4,
          "Creative focus and a marketing category preference suit a Digital Marketer.",
          "You prefer creative work in the Marketing & Business category.", "Work preferences"),
    # --- alternative combination rules ---
    _rule("R29", "C2", [sk("business_analysis", 3), sk("data_analysis", 4), sk("statistics", 3)], 6,
          "Business-aware data skills indicate a Data Analyst.",
          "Your business understanding combined with strong data analysis fits data analyst roles.", "Alternative combinations"),
    _rule("R30", "C8", [sk("data_analysis", 4), sk("communication", 4), it("Business")], 6,
          "Data skills, communication and business interest indicate a Business Analyst.",
          "You analyse data well, communicate clearly and are interested in business.", "Alternative combinations"),
    _rule("R31", "C4", [sk("data_analysis", 4), sk("programming", 4), sk("statistics", 4)], 6,
          "Programming with strong data and statistics skills indicates an AI Engineer.",
          "Programming plus advanced data analysis and statistics is a strong base for machine learning.", "Alternative combinations"),
    _rule("R32", "C1", [sk("programming", 4), sk("database_management", 4)], 6,
          "Programming and database mastery indicates a Software Developer.",
          "Advanced programming and database skills fit backend and full-stack development.", "Alternative combinations"),
    _rule("R33", "C9", [sk("programming", 3), it("Mobile Applications"), sk("uiux_design", 3)], 6,
          "Mobile interest with programming and UI skill indicates a Mobile App Developer.",
          "You want to build mobile apps and can both code and design interfaces.", "Alternative combinations"),
    _rule("R34", "C5", [sk("uiux_design", 4), sk("communication", 4), it("Graphic Design")], 6,
          "UI/UX skill, communication and design interest indicate a UI/UX Designer.",
          "You can design interfaces, explain your decisions and enjoy design.", "Alternative combinations"),
    _rule("R35", "C3", [sk("linux", 4), sk("cybersecurity", 4)], 7,
          "Strong Linux and cybersecurity indicate a Cybersecurity Specialist.",
          "Advanced Linux and cybersecurity skills are the core of security engineering.", "Alternative combinations"),
    _rule("R36", "C10", [sk("programming", 4), sk("cloud_computing", 4)], 6,
          "Programming with cloud skill indicates a Cloud Engineer.",
          "Programming and cloud skills fit infrastructure-as-code and DevOps work.", "Alternative combinations"),
    _rule("R37", "C6", [sk("networking", 4), sk("cybersecurity", 3), it("Networking")], 6,
          "Networking skill and interest with security awareness indicate a Network Engineer.",
          "You like networking, are skilled at it and understand security basics.", "Alternative combinations"),
    _rule("R38", "C1", [sk("programming", 4), it("Problem Solving"), sk("logical_thinking", 3)], 5,
          "Programming with problem solving interest indicates a Software Developer.",
          "You can program and enjoy solving problems.", "Alternative combinations"),
]


def get_rules():
    """Built-in recommendation rules (copies)."""
    from copy import deepcopy
    return deepcopy(RECOMMENDATION_RULES)


def get_derivation_rules():
    from copy import deepcopy
    return deepcopy(DERIVATION_RULES)


def validate_rule(rule):
    """Return a list of structural problems for a rule dictionary (empty list = valid)."""
    problems = []
    for key in ("rule_id", "career", "conditions", "description", "explanation", "weight"):
        if key not in rule or rule[key] in (None, "", []):
            problems.append("missing " + key)
    for cond in rule.get("conditions", []):
        if cond.get("op") not in (">=", "==", "in"):
            problems.append("bad operator in " + str(rule.get("rule_id")))
        if cond.get("type") == "skill" and cond.get("fact") not in ASSESSED_SKILLS and cond.get("fact") not in (
                "logical_thinking", "problem_solving", "creativity", "analytical_thinking", "hardware_knowledge", "marketing"):
            problems.append("unknown skill " + str(cond.get("fact")))
    return problems
