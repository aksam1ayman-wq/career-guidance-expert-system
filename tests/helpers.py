from expert_system.knowledge_base import ASSESSED_SKILLS


def make_profile(skills=None, interests=None, personality=None, preferences=None, **extra):
    """Complete, valid profile with neutral defaults; override pieces per test."""
    profile = {
        "full_name": "Test User", "age": "21", "education_level": "bachelor", "university_major": "Computer Science",
        "academic_year": "Third year", "experience_level": "beginner",
        "skills": {k: 1 for k in ASSESSED_SKILLS},
        "interests": ["Research"],
        "personality": {"complex_problems": "mid", "work_style": "balanced", "learning_tech": "mid", "creative": "mid",
                        "analytical": "mid", "people": "mid", "practical_theory": "balanced"},
        "preferences": {"environment": "hybrid", "category": "none", "remote": "maybe", "continue_learning": "high",
                        "balance": "balanced"},
    }
    profile["skills"].update(skills or {})
    if interests is not None:
        profile["interests"] = interests
    profile["personality"].update(personality or {})
    profile["preferences"].update(preferences or {})
    profile.update(extra)
    return profile


def top_names(result, n=3):
    return [r["career"]["name"] for r in result["top"][:n]]
