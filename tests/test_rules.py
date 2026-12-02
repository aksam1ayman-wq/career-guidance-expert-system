from expert_system import rules, knowledge_base as kb
from expert_system.inference_engine import evaluate_rule, build_facts, forward_chain
from tests.helpers import make_profile


def facts_for(**kw):
    facts = build_facts(make_profile(**kw))
    memory, _ = forward_chain(facts, rules.get_derivation_rules())
    return memory


def test_at_least_30_rules_with_unique_ids_and_required_fields():
    rs = rules.get_rules()
    assert len(rs) >= 30
    assert len({r["rule_id"] for r in rs}) == len(rs)
    for r in rs:
        assert rules.validate_rule(r) == []
        assert r["career"] in kb.get_careers()
        assert r["weight"] > 0


def test_at_least_10_careers_with_required_fields():
    careers = kb.get_careers()
    assert len(careers) >= 10
    for c in careers.values():
        for key in ("id", "name", "description", "required_skills", "related_interests", "personality",
                    "min_skill_levels", "category", "learning_recommendations", "roadmap"):
            assert key in c


def test_rule_r1_full_match():
    memory = facts_for(skills={"programming": 5, "mathematics": 4}, personality={"complex_problems": "high", "analytical": "high"})
    r1 = next(r for r in rules.get_rules() if r["rule_id"] == "R1")
    assert evaluate_rule(r1, memory)["status"] == "full"


def test_rule_partial_and_none():
    r3 = next(r for r in rules.get_rules() if r["rule_id"] == "R3")  # networking>=4, cyber>=3, interest
    partial = evaluate_rule(r3, facts_for(skills={"networking": 5, "cybersecurity": 1}, interests=["Cybersecurity"]))
    assert partial["status"] == "partial"
    none = evaluate_rule(r3, facts_for(skills={"networking": 1}, interests=["Marketing"]))
    assert none["status"] == "none" and none["activation"] == 0.0


def test_interest_condition_requires_selection():
    r7 = next(r for r in rules.get_rules() if r["rule_id"] == "R7")
    assert evaluate_rule(r7, facts_for(skills={"communication": 5}, interests=["Marketing"]))["status"] == "full"
    assert evaluate_rule(r7, facts_for(skills={"communication": 5}, interests=["Research"]))["status"] == "partial"


def test_describe_condition_text():
    assert rules.describe_condition(rules.sk("programming", 4)) == "Programming >= 4"
    assert "Cybersecurity" in rules.describe_condition(rules.it("Cybersecurity"))


def test_validate_rule_detects_problems():
    assert rules.validate_rule({"rule_id": "X"})  # many missing fields
