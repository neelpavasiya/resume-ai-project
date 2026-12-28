def normalize_skill(skill: str) -> str:
    return skill.strip().lower()

def calculate_skill_coverage(candidate_skills, required_skills):
    candidate_set = {normalize_skill(item) for item in candidate_skills}
    required_set = {normalize_skill(item) for item in required_skills}
    if not required_set:
        return 1.0
    return len(candidate_set.intersection(required_set)) / len(required_set)

def skill_gap(candidate_skills, required_skills):
    candidate_set = {normalize_skill(item) for item in candidate_skills}
    matching = [skill for skill in required_skills if normalize_skill(skill) in candidate_set]
    missing = [skill for skill in required_skills if normalize_skill(skill) not in candidate_set]
    return matching, missing

def calculate_skill_readiness(candidate_skills, required_skills, preferred_skills=None):
    preferred_skills = preferred_skills or []
    matching_req, missing_req = skill_gap(candidate_skills, required_skills)
    matching_pref, missing_pref = skill_gap(candidate_skills, preferred_skills)
    
    req_coverage = len(matching_req) / len(required_skills) if required_skills else 1.0
    pref_coverage = len(matching_pref) / len(preferred_skills) if preferred_skills else 1.0
    
    overall_readiness = (req_coverage * 0.8) + (pref_coverage * 0.2)
    
    return {
        "req_coverage_pct": round(req_coverage * 100, 1),
        "pref_coverage_pct": round(pref_coverage * 100, 1),
        "overall_readiness_pct": round(overall_readiness * 100, 1),
        "matching_required": matching_req,
        "missing_required": missing_req,
        "matching_preferred": matching_pref,
        "missing_preferred": missing_pref
    }

LEARNING_PATH_MAPPING = {
    "sql": "Master SQL queries, JOINs, aggregations, window functions, and database indexing.",
    "python": "Focus on Python core syntax, data structures, OOP principles, and standard libraries.",
    "pandas": "Practice data manipulation, DataFrame filtering, merging, and missing data handling with Pandas.",
    "excel": "Learn advanced Excel formulas (VLOOKUP, INDEX/MATCH), Pivot Tables, and chart visualization.",
    "statistics": "Study probability distributions, hypothesis testing, p-values, regression analysis, and variance.",
    "power bi": "Practice building interactive dashboards, DAX measures, and data modeling in Power BI.",
    "tableau": "Learn Tableau calculated fields, parameters, dashboard design, and interactive storyboards.",
    "machine learning": "Study supervised/unsupervised algorithms, evaluation metrics (Precision, Recall, F1), and model validation.",
    "scikit-learn": "Implement ML pipelines, feature scaling, cross-validation, and hyperparameter tuning with Scikit-learn.",
    "deep learning": "Learn neural network architectures, backpropagation, activation functions, and PyTorch/TensorFlow frameworks.",
    "tensorflow": "Build sequential and functional neural network models using TensorFlow and Keras.",
    "pytorch": "Practice tensor operations, custom training loops, and dynamic computation graphs in PyTorch.",
    "nlp": "Learn text preprocessing, tokenization, TF-IDF, word embeddings, transformers, and sentiment analysis.",
    "computer vision": "Study image processing, OpenCV, convolutional neural networks (CNNs), and object detection.",
    "git": "Master version control with Git: branching, merging, pull requests, rebase, and GitHub workflows.",
    "rest api": "Learn RESTful principles, HTTP methods, JSON parsing, API authentication, and FastAPI/Flask.",
    "fastapi": "Build asynchronous Python web APIs, automatic Pydantic documentation, and request validation.",
    "docker": "Understand containerization, writing Dockerfiles, docker-compose, and deploying containerized services.",
    "aws": "Learn AWS core services: EC2, S3, IAM, Lambda, RDS, and cloud architecture fundamentals.",
    "etl": "Study Data Engineering ETL workflows, data validation, pipeline automation, and data warehousing."
}

def get_learning_recommendations(missing_skills):
    recommendations = []
    for skill in missing_skills:
        norm = normalize_skill(skill)
        advice = LEARNING_PATH_MAPPING.get(norm, f"Complete foundational tutorials and practical project work in {skill}.")
        recommendations.append({
            "skill": skill,
            "recommendation": advice
        })
    return recommendations
