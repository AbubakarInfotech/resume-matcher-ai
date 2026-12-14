"""Seeded synthetic data generator for resume-matcher-ai."""
import json
import random
from pathlib import Path

SEED = 42
N_CANDIDATES = 300
N_JOBS = 60
N_OUTCOMES = 1200

CITIES = ["Karachi", "Lahore", "Islamabad", "Rawalpindi",
          "Faisalabad", "Peshawar", "Multan", "Quetta"]

# Har skill ke "messy" naam (real resumes mein aisi spelling hoti hai)
SKILL_VARIANTS = {
    "python": ["python", "Python", "Python3", "py", "PYTHON"],
    "sql": ["sql", "SQL", "MySQL", "postgres sql", "T-SQL"],
    "machine learning": ["machine learning", "ML", "Machine-Learning", "ml basics"],
    "fastapi": ["fastapi", "FastAPI", "fast api"],
    "pandas": ["pandas", "Pandas", "pd"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit Learn"],
    "docker": ["docker", "Docker", "dockerized apps"],
    "git": ["git", "Git", "github"],
    "nlp": ["nlp", "NLP", "natural language processing"],
    "excel": ["excel", "MS Excel", "Excel"],
}


def generate_candidates(rng, n=N_CANDIDATES):
    candidates = []
    for i in range(1, n + 1):
        skills = rng.sample(list(SKILL_VARIANTS), k=rng.randint(2, 6))
        messy = [rng.choice(SKILL_VARIANTS[s]) for s in skills]
        candidates.append({
            "candidate_id": f"C{i:04d}",
            "city": rng.choice(CITIES),
            "years_exp": rng.choice([0, 0, 1, 1, 2, 3, 4, 5, 7, 10]),
            "raw_skills": ", ".join(messy),
        })
    return candidates

JOB_TITLES = ["Data Analyst", "ML Engineer", "Backend Developer",
              "Data Scientist", "AI Intern", "NLP Engineer",
              "Python Developer", "BI Analyst"]


def generate_jobs(rng, n=N_JOBS):
    jobs = []
    for i in range(1, n + 1):
        required = rng.sample(list(SKILL_VARIANTS), k=rng.randint(2, 4))
        jobs.append({
            "job_id": f"J{i:03d}",
            "title": rng.choice(JOB_TITLES),
            "city": rng.choice(CITIES),
            "min_years_exp": rng.choice([0, 0, 1, 2, 3, 5]),
            "required_skills": required,
        })
    return jobs
def _skill_overlap(candidate, job):
    """Candidate ke kitne skills job ki required skills se match hote hain (0 se 1)."""
    cand_text = candidate["raw_skills"].lower()
    hits = 0
    for skill in job["required_skills"]:
        variants = [v.lower() for v in SKILL_VARIANTS[skill]]
        if any(v in cand_text for v in variants):
            hits += 1
    return hits / len(job["required_skills"])


def generate_outcomes(rng, candidates, jobs, n=N_OUTCOMES):
    outcomes = []
    for i in range(1, n + 1):
        cand = rng.choice(candidates)
        job = rng.choice(jobs)
        overlap = _skill_overlap(cand, job)
        exp_ok = cand["years_exp"] >= job["min_years_exp"]
        score = overlap * 0.7 + (0.3 if exp_ok else 0.0)
        score += rng.uniform(-0.15, 0.15)  # thoda noise, taake sab kuch perfect na ho
        if score >= 0.75:
            result = "hired"
        elif score >= 0.5:
            result = "interview"
        else:
            result = "rejected"
        outcomes.append({
            "outcome_id": f"O{i:05d}",
            "candidate_id": cand["candidate_id"],
            "job_id": job["job_id"],
            "result": result,
            "timestamp": f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}T{rng.randint(0, 23):02d}:00:00",
        })
    return outcomes


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def generate_all(out_dir="data/synthetic"):
    rng = random.Random(SEED)
    candidates = generate_candidates(rng)
    jobs = generate_jobs(rng)
    outcomes = generate_outcomes(rng, candidates, jobs)
    write_jsonl(Path(out_dir) / "candidates.jsonl", candidates)
    write_jsonl(Path(out_dir) / "jobs.jsonl", jobs)
    write_jsonl(Path(out_dir) / "outcomes.jsonl", outcomes)
    return candidates, jobs, outcomes
if __name__ == "__main__":
    candidates, jobs, outcomes = generate_all()
    print(len(candidates), "candidates,", len(jobs), "jobs,", len(outcomes), "outcomes")
    for result in ("hired", "interview", "rejected"):
        print(result, sum(1 for o in outcomes if o["result"] == result))