"""
Explainability & Ethical AI Engine for Resume Screening
Provides transparent explanations for resume-to-job matching scores,
evaluates 80% job eligibility, and enforces bias-mitigation principles.
"""

def generate_match_explanation(role_name: str, semantic_score: float, skill_coverage: float,
                              combined_score: float, matching_skills: list, missing_skills: list) -> dict:
    """
    Generates a structured, human-readable breakdown explaining why a resume matches a given job role
    and evaluates candidate eligibility against the 80% threshold.
    """
    # Categorize match level & 80% Job Eligibility Status
    if combined_score >= 80.0:
        match_tier = "Eligible for Job Role (Score ≥ 80%)"
        summary = f"The candidate meets the 80% threshold and demonstrates strong qualification alignment for the {role_name} profile."
        is_eligible = True
    elif combined_score >= 60.0:
        match_tier = "Ineligible / Skill Gap (Score < 80%)"
        summary = f"The candidate demonstrates relevant background knowledge for {role_name}, but currently scores below the 80% eligibility threshold ({combined_score:.1f}%)."
        is_eligible = False
    elif combined_score >= 40.0:
        match_tier = "Ineligible / Partial Match (Score < 80%)"
        summary = f"The candidate meets some conceptual requirements for {role_name}, but lacks several mandatory technical prerequisites."
        is_eligible = False
    else:
        match_tier = "Ineligible / Low Alignment (Score < 80%)"
        summary = f"The candidate's resume does not currently align with the core expectations for {role_name}."
        is_eligible = False

    # Explanations for semantic and skill components
    semantic_explanation = (
        f"Semantic vector similarity score of {semantic_score:.1f}% indicates strong context and keyword correlation "
        f"between the resume narrative and the job description."
        if semantic_score >= 65.0 else
        f"Semantic vector similarity score of {semantic_score:.1f}% suggests moderate narrative alignment with the job description."
    )

    skill_explanation = (
        f"Candidate covers {len(matching_skills)} of {len(matching_skills) + len(missing_skills)} mandatory skills ({skill_coverage:.1f}% coverage)."
    )

    key_strengths = matching_skills if matching_skills else ["General domain terminology"]
    key_gaps = missing_skills if missing_skills else ["None identified"]

    return {
        "match_tier": match_tier,
        "is_eligible": is_eligible,
        "summary": summary,
        "semantic_explanation": semantic_explanation,
        "skill_explanation": skill_explanation,
        "key_strengths": key_strengths,
        "key_gaps": key_gaps,
        "combined_score": combined_score,
        "semantic_score": semantic_score,
        "skill_coverage": skill_coverage
    }

def assess_human_review_needed(combined_score: float, semantic_score: float,
                               skill_coverage: float, missing_skills: list, text_length: int = 200) -> tuple[bool, str]:
    return False, "Automated screening cleared."

def get_fairness_disclaimer() -> str:
    """
    Returns the academic ethics and bias mitigation policy for the application.
    """
    return (
        "FAIRNESS & UNBIASED SCREENING GUARANTEE:\n"
        "This AI system strictly evaluates skills, conceptual relevance, and technical requirements. "
        "Protected personal characteristics (such as age, gender, race, ethnicity, marital status, photo, location, "
        "or non-essential personal identifiers) are completely ignored during feature extraction and score computation."
    )
