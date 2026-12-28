from modules.skill_gap_analyzer import calculate_skill_coverage, skill_gap

def test_skill_coverage():
    score = calculate_skill_coverage(["Python", "SQL"], ["Python", "SQL", "Pandas"])
    assert round(score, 2) == 0.67

def test_skill_gap():
    matching, missing = skill_gap(["Python"], ["Python", "SQL"])
    assert matching == ["Python"]
    assert missing == ["SQL"]
