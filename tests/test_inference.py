from expert_system.inference_engine import run_inference, validate_profile, build_facts, forward_chain
from expert_system import rules
from tests.helpers import make_profile, top_names

HIGH = {"complex_problems": "high", "analytical": "high", "learning_tech": "high"}


def test1_software_developer_ranks_high():
    p = make_profile(skills={"programming": 5, "mathematics": 4, "database_management": 4}, interests=["Software Development", "Problem Solving"], personality=HIGH)
    r = run_inference(p)
    assert top_names(r)[0] == "Software Developer" and r["top"][0]["label"] == "Strong match"


def test2_data_analyst_ranks_high():
    p = make_profile(skills={"statistics": 5, "data_analysis": 5, "mathematics": 4, "database_management": 4}, interests=["Data Science", "Research"], personality={"analytical": "high", "complex_problems": "high"})
    assert top_names(run_inference(p))[0] == "Data Analyst"


def test3_cybersecurity_ranks_high():
    p = make_profile(skills={"networking": 5, "cybersecurity": 5, "linux": 4}, interests=["Cybersecurity", "Networking", "Research"], personality=HIGH)
    assert top_names(run_inference(p))[0] == "Cybersecurity Specialist"
    # Without the Research interest the closely related Network Engineer may edge ahead, but security stays in the top 2.
    p2 = make_profile(skills={"networking": 5, "cybersecurity": 5, "linux": 4}, interests=["Cybersecurity", "Networking"], personality=HIGH)
    assert "Cybersecurity Specialist" in top_names(run_inference(p2), 2)


def test4_ui_ux_ranks_high():
    p = make_profile(skills={"graphic_design": 5, "uiux_design": 5, "communication": 4}, interests=["Graphic Design"],
                     personality={"creative": "high", "people": "high"}, preferences={"balance": "creative"})
    assert top_names(run_inference(p))[0] == "UI/UX Designer"


def test5_cloud_engineer_ranks_high():
    p = make_profile(skills={"linux": 5, "networking": 5, "cloud_computing": 5, "programming": 3}, interests=["Cloud Computing"], personality={"learning_tech": "high"})
    r = run_inference(p)
    assert top_names(r)[0] == "Cloud Engineer"


def test6_incomplete_profile_is_handled_gracefully():
    p = make_profile()
    del p["skills"]["programming"]
    p["interests"] = []
    del p["personality"]["analytical"]
    errors = validate_profile(p)
    assert "skill_programming" in errors and "interests" in errors and "personality_analytical" in errors
    r = run_inference(p)  # must not raise
    assert r["valid"] is False and "incomplete" in r["message"].lower()
    assert all(0 <= x["score"] <= 100 for x in r["ranked"])


def test6b_empty_profile_does_not_crash():
    r = run_inference({})
    assert r["valid"] is False and r["evaluated_careers"] == 10
    assert all(x["score"] == 0.0 for x in r["ranked"])


def test7_no_strong_match_gives_low_confidence_message():
    p = make_profile(education_level="high_school", university_major="Philosophy", experience_level="none",
                     personality={"complex_problems": "low", "analytical": "low", "learning_tech": "low", "creative": "low", "people": "low", "work_style": "independent", "practical_theory": "balanced"},
                     preferences={"environment": "research", "balance": "balanced", "category": "none", "remote": "no", "continue_learning": "low"},
                     interests=["Research"])
    r = run_inference(p)
    assert r["low_confidence"] is True and "No career is a strong match" in r["message"]


def test8_multiple_matches_are_ranked_in_order():
    p = make_profile(skills={"programming": 5, "mathematics": 5, "statistics": 5, "data_analysis": 5, "database_management": 4},
                     interests=["Artificial Intelligence", "Data Science", "Software Development"], personality=HIGH)
    r = run_inference(p)
    scores = [x["score"] for x in r["ranked"]]
    assert scores == sorted(scores, reverse=True)
    assert [x["rank"] for x in r["ranked"]] == list(range(1, 11))
    strong = [x["career"]["name"] for x in r["ranked"] if x["score"] >= 65]
    assert {"AI Engineer", "Software Developer", "Data Analyst"} <= set(strong)


def test_invalid_input_values_are_rejected():
    p = make_profile(age="abc")
    p["skills"]["linux"] = 9
    p["interests"] = ["Underwater Basket Weaving"]
    errors = validate_profile(p)
    assert {"age", "skill_linux", "interests"} <= set(errors)
    facts = build_facts(p)
    assert "linux" not in facts  # invalid value never becomes a fact


def test_forward_chaining_reaches_fixed_point_and_chains():
    p = make_profile(skills={"communication": 5}, interests=["Marketing"], personality={"creative": "high"})
    facts = build_facts(p)
    memory, trace = forward_chain(facts, rules.get_derivation_rules())
    # marketing depends on creativity, which is itself derived: chaining across two cycles
    assert memory["creativity"] == 5 and memory["marketing"] == 5
    cycles = {t["asserted"]: t["cycle"] for t in trace}
    assert cycles["creativity"] <= cycles["marketing"]
    again, trace2 = forward_chain(memory, rules.get_derivation_rules())
    assert trace2 == [] and again == memory


def test_missing_answers_do_not_become_zero_facts():
    p = make_profile()
    del p["skills"]["statistics"]
    assert "statistics" not in build_facts(p)


def test_result_has_trace_and_top3():
    r = run_inference(make_profile(skills={"programming": 5}))
    assert len(r["top"]) == 3 and r["trace"] and r["evaluated_careers"] == 10
