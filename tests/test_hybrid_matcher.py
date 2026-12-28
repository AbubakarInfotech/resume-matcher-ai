from src.matcher.ranking.hybrid_matcher import rank, combine_scores, load_config

JOB = {
    "mandatory_skills": ["python", "fastapi", "sql", "rest api"],
    "preferred_skills": ["docker", "git"],
    "description": "python fastapi sql rest api backend developer",
    "required_years": 2,
}


def test_strong_resume_has_no_missing_required():
    result = rank("Built a REST API with FastAPI and SQL in Python. I use Git.", 3, JOB)
    assert result["missing_required"] == []


def test_score_is_between_0_and_100():
    result = rank("Passionate team player with leadership skills", 0, JOB)
    assert 0.0 <= result["score"] <= 100.0


def test_guardrail_caps_score_when_mandatory_is_low():
    cfg = load_config()
    score = combine_scores(0.25, 1.0, 1.0, 1.0, cfg)
    assert score == 55.0


def test_guardrail_does_not_apply_at_exactly_half():
    cfg = load_config()
    score = combine_scores(0.50, 1.0, 1.0, 1.0, cfg)
    assert score > 55.0