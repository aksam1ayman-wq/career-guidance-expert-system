import pytest
from expert_system import scoring, knowledge_base as kb


def test_weights_sum_to_100():
    assert sum(scoring.WEIGHTS.values()) == 100


def test_level_ratio_bounds_and_division_by_zero():
    assert scoring.level_ratio(1, 4) == 0
    assert scoring.level_ratio(4, 4) == 1
    assert scoring.level_ratio(5, 4) == 1
    assert scoring.level_ratio(None, 4) is None
    assert scoring.level_ratio(3, 1) == 1.0  # minimum 1 must not divide by zero


def test_combine_is_bounded():
    assert scoring.combine({k: 1.0 for k in scoring.WEIGHTS}) == 100.0
    assert scoring.combine({k: 0.0 for k in scoring.WEIGHTS}) == 0.0
    assert scoring.combine({k: 5.0 for k in scoring.WEIGHTS}) == 100.0   # out-of-range input is clamped
    assert scoring.combine({k: -3.0 for k in scoring.WEIGHTS}) == 0.0


def test_combine_missing_data_not_counted_as_zero():
    # only one component answered at 80%: score is 80, not 80% * weight share
    assert scoring.combine({"technical": 0.8}) == 80.0
    assert scoring.combine({}) == 0.0  # nothing evaluable, no division by zero


def test_unrelated_skills_earn_nothing():
    career = kb.get_careers()["C5"]  # UI/UX Designer
    base = {"graphic_design": 3, "uiux_design": 3, "creativity": 3, "communication": 3}
    r1, _ = scoring.skill_compatibility(career, base)
    r2, _ = scoring.skill_compatibility(career, dict(base, programming=5, networking=5))
    assert r1 == r2


def test_skill_compatibility_ignores_unanswered():
    career = kb.get_careers()["C1"]
    ratio, details = scoring.skill_compatibility(career, {"programming": 4})
    assert ratio == 1.0 and len(details) == 4
    ratio, _ = scoring.skill_compatibility(career, {})
    assert ratio is None


def test_labels():
    assert scoring.label_for(80) == "Strong match"
    assert scoring.label_for(50) == "Moderate match"
    assert scoring.label_for(10) == "Weak match"
