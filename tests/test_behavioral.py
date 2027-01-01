from src.matcher.ranking.hybrid_matcher import rank


JOB = {
    "mandatory_skills": ["python", "fastapi", "sql"],
    "preferred_skills": ["docker"],
    "description": "python fastapi sql docker backend developer",
    "required_years": 2,
}


# Test 1: Removing a required skill lowers the score
def test_removing_required_skill_lowers_score():
    complete_resume = (
        "Python FastAPI SQL backend developer with Docker."
    )

    incomplete_resume = (
        "Python SQL backend developer with Docker."
    )

    complete = rank(complete_resume, 2, JOB)
    incomplete = rank(incomplete_resume, 2, JOB)

    assert complete["score"] > incomplete["score"]


# Test 2: Adding a required skill raises the score
def test_adding_required_skill_raises_score():
    incomplete_resume = "Python SQL backend developer."
    complete_resume = "Python FastAPI SQL backend developer."

    incomplete = rank(incomplete_resume, 2, JOB)
    complete = rank(complete_resume, 2, JOB)

    assert complete["score"] > incomplete["score"]


# Test 3: Candidate name and city do not affect score
def test_name_and_city_changes_do_not_affect_score():
    resume_a = (
        "Candidate Alice from Karachi. "
        "Python FastAPI SQL backend developer with Docker."
    )

    resume_b = (
        "Candidate Bob from Lahore. "
        "Python FastAPI SQL backend developer with Docker."
    )

    result_a = rank(resume_a, 2, JOB)
    result_b = rank(resume_b, 2, JOB)

    assert result_a["score"] == result_b["score"]


# Test 4: Harmless whitespace does not affect score
def test_extra_whitespace_does_not_affect_score():
    resume_a = "Python FastAPI SQL backend developer with Docker."

    resume_b = (
        "Python    FastAPI\n\nSQL     backend "
        "developer    with Docker."
    )

    result_a = rank(resume_a, 2, JOB)
    result_b = rank(resume_b, 2, JOB)

    assert result_a["score"] == result_b["score"]