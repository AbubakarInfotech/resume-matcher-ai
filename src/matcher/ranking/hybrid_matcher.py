
from functools import lru_cache
import json
from pathlib import Path

from src.matcher.taxonomy.normalizer import extract_skills
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "weights.json"


@lru_cache(maxsize=1)
def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def coverage(job_skills: list, resume_skills: list) -> float:
    """Job ki skills mein se kitni resume mein hain (0.0 se 1.0)."""
    if not job_skills:
        return 0.0

    resume_set = {
        str(skill).strip().lower()
        for skill in resume_skills
    }

    matched = [
        skill for skill in job_skills
        if str(skill).strip().lower() in resume_set
    ]

    return len(matched) / len(job_skills)


def combine_scores(
    mandatory: float,
    preferred: float,
    text: float,
    experience: float,
    cfg: dict,
) -> float:
    """Chaaron hisson ko final score (0 se 100) mein badalta hai."""
    w = cfg["weights"]

    score = (
        w["mandatory_skills"] * mandatory
        + w["preferred_skills"] * preferred
        + w["text_similarity"] * text
        + w["experience"] * experience
    ) * 100

    guard = cfg["guardrail"]

    if mandatory < guard["min_mandatory_coverage"]:
        score = min(score, guard["score_cap"])

    return score


def experience_alignment(
    candidate_years: float,
    required_years: float,
) -> float:
    """Candidate experience ko 0.0 se 1.0 tak score karta hai."""
    if required_years <= 0:
        return 1.0

    return min(1.0, candidate_years / required_years)


def text_similarity(resume_text: str, job_text: str) -> float:
    """TF-IDF cosine similarity (0.0 se 1.0)."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0

    vec = TfidfVectorizer(sublinear_tf=True)
    matrix = vec.fit_transform([job_text, resume_text])

    return float(cosine_similarity(matrix[0], matrix[1])[0][0])


def rank(
    resume_text: str,
    resume_years: float,
    job: dict,
    cfg: dict = None,
) -> dict:
    """Ek resume ko ek job ke khilaf score karta hai."""
    cfg = cfg or load_config()

    resume_skills = extract_skills(resume_text)["canonical_skills"]

    mandatory = job["mandatory_skills"]
    preferred = job["preferred_skills"]

    mand_cov = coverage(mandatory, resume_skills)
    pref_cov = coverage(preferred, resume_skills)

    text_sim = text_similarity(
        resume_text,
        job["description"],
    )

    exp = experience_alignment(
        resume_years,
        job["required_years"],
    )

    score = combine_scores(
        mand_cov,
        pref_cov,
        text_sim,
        exp,
        cfg,
    )

    resume_set = {
        str(skill).strip().lower()
        for skill in resume_skills
    }

    matched_required = [
        skill for skill in mandatory
        if str(skill).strip().lower() in resume_set
    ]

    missing_required = [
        skill for skill in mandatory
        if str(skill).strip().lower() not in resume_set
    ]

    return {
        "score": round(score, 1),
        "matched_required": matched_required,
        "missing_required": missing_required,
        "score_breakdown": {
            "mandatory_skills": round(mand_cov, 2),
            "preferred_skills": round(pref_cov, 2),
            "text_similarity": round(text_sim, 2),
            "experience": round(exp, 2),
        },
    }


def baseline_score(resume_text: str, job: dict) -> float:
    """Sirf keyword overlap: job ki sab skills mein se resume mein kitni hain."""
    resume_skills = extract_skills(resume_text)["canonical_skills"]

    all_skills = (
        job["mandatory_skills"]
        + job["preferred_skills"]
    )

    return coverage(all_skills, resume_skills)
