from modules.skill_extractor import extract_skills

def test_extract_skills():
    text = "I use Python, SQL, Pandas and Machine Learning."
    skills = extract_skills(text)
    names = {item["skill"] for item in skills}
    assert "Python" in names
    assert "SQL" in names
    assert "Pandas" in names
    assert "Machine Learning" in names
