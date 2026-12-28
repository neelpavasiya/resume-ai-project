from modules.explainability_engine import generate_match_explanation, get_fairness_disclaimer

def test_generate_match_explanation():
    explanation = generate_match_explanation(
        role_name="Data Analyst",
        semantic_score=85.0,
        skill_coverage=80.0,
        combined_score=83.0,
        matching_skills=["Python", "SQL"],
        missing_skills=["Tableau"]
    )
    assert "Eligible" in explanation["match_tier"]
    assert explanation["is_eligible"] is True
    assert "Python" in explanation["key_strengths"]
    assert "Tableau" in explanation["key_gaps"]

def test_fairness_disclaimer():
    disclaimer = get_fairness_disclaimer()
    assert "FAIRNESS & UNBIASED SCREENING" in disclaimer
