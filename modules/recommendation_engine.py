import json
from pathlib import Path
import streamlit as st
from config.settings import SEMANTIC_WEIGHT, SKILL_WEIGHT, TOP_RECOMMENDATIONS
from modules.embedding_engine import semantic_similarity_batch
from modules.skill_gap_analyzer import calculate_skill_coverage, skill_gap, calculate_skill_readiness, get_learning_recommendations
from modules.explainability_engine import generate_match_explanation, assess_human_review_needed

@st.cache_data
def load_job_roles(path=None):
    path = path or Path(__file__).resolve().parents[1] / "data" / "job_roles.json"
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

def recommend_roles(resume_text, candidate_skills, roles=None):
    roles = roles or load_job_roles()
    
    # Extract skill names
    if candidate_skills and isinstance(candidate_skills[0], dict):
        candidate_skill_names = [item["skill"] for item in candidate_skills]
    else:
        candidate_skill_names = list(candidate_skills) if candidate_skills else []
        
    word_count = len(resume_text.split())

    # Build role text strings for batch embedding
    role_texts = [
        " ".join([
            role.get("role_name", ""),
            role.get("description", ""),
            "Required skills: " + ", ".join(role.get("required_skills", [])),
            "Preferred skills: " + ", ".join(role.get("preferred_skills", []))
        ])
        for role in roles
    ]

    # Compute ALL semantic similarity scores in 1 matrix operation (~0.05s)
    semantic_scores = semantic_similarity_batch(resume_text, role_texts)

    results = []

    for idx, role in enumerate(roles):
        required = role.get("required_skills", [])
        preferred = role.get("preferred_skills", [])
        
        skill_coverage = calculate_skill_coverage(candidate_skill_names, required)
        matching, missing = skill_gap(candidate_skill_names, required)
        readiness = calculate_skill_readiness(candidate_skill_names, required, preferred)
        
        semantic = semantic_scores[idx]
        
        # Preferred skill bonus (up to 5% bonus)
        pref_matching, _ = skill_gap(candidate_skill_names, preferred)
        pref_bonus = 0.05 * (len(pref_matching) / len(preferred)) if preferred else 0.0
        
        combined_raw = (semantic * SEMANTIC_WEIGHT) + (skill_coverage * SKILL_WEIGHT) + pref_bonus
        combined_score = round(min(1.0, combined_raw) * 100, 2)
        semantic_score = round(semantic * 100, 2)
        skill_coverage_score = round(skill_coverage * 100, 2)
        
        explanation = generate_match_explanation(
            role_name=role["role_name"],
            semantic_score=semantic_score,
            skill_coverage=skill_coverage_score,
            combined_score=combined_score,
            matching_skills=matching,
            missing_skills=missing
        )
        
        requires_human, review_reason = assess_human_review_needed(
            combined_score=combined_score,
            semantic_score=semantic_score,
            skill_coverage=skill_coverage_score,
            missing_skills=missing,
            text_length=word_count
        )
        
        learning_paths = get_learning_recommendations(missing)

        results.append({
            "role_name": role["role_name"],
            "category": role.get("category", "General"),
            "semantic_score": semantic_score,
            "skill_coverage": skill_coverage_score,
            "combined_score": combined_score,
            "matching_skills": matching,
            "missing_skills": missing,
            "matching_preferred": pref_matching,
            "description": role.get("description", ""),
            "required_skills": required,
            "preferred_skills": preferred,
            "readiness": readiness,
            "explanation": explanation,
            "requires_human_review": requires_human,
            "human_review_reason": review_reason,
            "learning_paths": learning_paths
        })
        
    sorted_results = sorted(results, key=lambda item: item["combined_score"], reverse=True)
    return sorted_results[:TOP_RECOMMENDATIONS]
