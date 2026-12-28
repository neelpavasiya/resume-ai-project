import json
import re
from pathlib import Path
import streamlit as st

@st.cache_data
def load_skill_taxonomy(path=None):
    path = path or Path(__file__).resolve().parents[1] / "data" / "skills.json"
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

def _pattern_for_skill(skill: str) -> str:
    escaped = re.escape(skill.lower())
    return rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"

def extract_skills(text: str, taxonomy=None):
    taxonomy = taxonomy or load_skill_taxonomy()
    lowered = text.lower()
    found = []
    seen = set()
    
    for category, skills in taxonomy.items():
        for skill in skills:
            pattern = _pattern_for_skill(skill)
            matches = list(re.finditer(pattern, lowered))
            if matches and skill.lower() not in seen:
                seen.add(skill.lower())
                count = len(matches)
                proficiency = "Basic"
                if count >= 3 or ("expert" in lowered or "senior" in lowered or "lead" in lowered or "advanced" in lowered):
                    proficiency = "Advanced"
                elif count == 2 or ("proficient" in lowered or "experience" in lowered or "built" in lowered or "developed" in lowered):
                    proficiency = "Intermediate"
                    
                found.append({
                    "skill": skill,
                    "category": category,
                    "frequency": count,
                    "proficiency": proficiency
                })
    return found

def group_skills_by_category(skills_list):
    grouped = {}
    for item in skills_list:
        cat = item.get("category", "General")
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(item)
        
    return grouped
