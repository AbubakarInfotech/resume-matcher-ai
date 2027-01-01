from fastapi.testclient import TestClient

from src.matcher.api.main import app

client = TestClient(app)

VALID = {
    "candidate_resume": "BSCS grad skilled in Python, SQL, FastAPI, Git",
    "candidate_years_exp": 1.5,
    "job_title": "Junior AI Engineer",
    "required_skills": ["python", "fastapi", "sql", "docker"],
    "preferred_skills": ["pytest", "redis"],
}


def test_healthz_returns_ok():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_valid_request_returns_200():
    response = client.post("/api/v1/match", json=VALID)
    assert response.status_code == 200


def test_negative_experience_returns_422():
    bad = {**VALID, "candidate_years_exp": -5}
    response = client.post("/api/v1/match", json=bad)
    assert response.status_code == 422


def test_too_many_skills_returns_422():
    bad = {**VALID, "required_skills": ["python"] * 101}
    response = client.post("/api/v1/match", json=bad)
    assert response.status_code == 422
    
    
def test_oversized_resume_returns_422():
    bad = {**VALID, "candidate_resume": "a" * (50 * 1024 + 1)}
    response = client.post("/api/v1/match", json=bad)
    assert response.status_code == 422
    
def test_valid_request_returns_expected_fields():
    data = client.post("/api/v1/match", json=VALID).json()
    assert data["missing_required"] == ["docker"]
    assert 0 <= data["score"] <= 100
    assert data["request_id"].startswith("req_")
    
    
    
    
def test_multibyte_oversized_resume_returns_422():
    bad = {**VALID, "candidate_resume": "é" * 25_601}
    response = client.post("/api/v1/match", json=bad)
    assert response.status_code == 422 
def test_multibyte_oversized_resume_returns_422():
    bad = {**VALID, "candidate_resume": "é" * 25_601}
    response = client.post("/api/v1/match", json=bad)
    assert response.status_code == 422