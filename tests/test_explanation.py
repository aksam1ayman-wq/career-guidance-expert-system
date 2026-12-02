from expert_system.explanation import explain_recommendation
from expert_system.inference_engine import run_inference
from tests.helpers import make_profile


def test_explanation_uses_actual_results():
    p = make_profile(skills={"programming": 5, "mathematics": 4, "database_management": 2},
                     interests=["Software Development"], personality={"complex_problems": "high", "analytical": "high"})
    r = run_inference(p)
    item = r["top"][0]
    ex = explain_recommendation(item)
    assert ex["career"] == "Software Developer"
    assert "Programming" in ex["matching_skills"]
    assert any(m["rule_id"] == "R1" for m in ex["matched_rules"])
    assert "Database Management" in [s["skill"] for s in ex["skills_to_improve"]]
    assert "Software Development" in ex["matching_interests"]
    assert "R1" in ex["why"]


def test_explanation_never_invents_matches_for_empty_profile():
    r = run_inference(make_profile())
    for item in r["top"]:
        ex = explain_recommendation(item)
        # every "matching skill" must really meet its minimum in the inference result
        met = [d for d in item["skill_details"] if d["met"]]
        assert len(ex["matching_skills"]) == len(met)
        assert all(d["value"] >= d["minimum"] for d in met)
        assert ex["matched_rules"] == [] or all(m["status"] in ("full", "partial") for m in ex["matched_rules"])
        assert ex["skills_to_improve"]
