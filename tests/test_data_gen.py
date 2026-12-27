import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from matcher.data_gen import generate_all


def test_counts(tmp_path):
    candidates, jobs, outcomes = generate_all(tmp_path)
    assert len(candidates) == 300
    assert len(jobs) == 60
    assert len(outcomes) == 1200


def test_two_runs_are_identical(tmp_path):
    run1 = tmp_path / "run1"
    run2 = tmp_path / "run2"
    generate_all(run1)
    generate_all(run2)
    for name in ("candidates.jsonl", "jobs.jsonl", "outcomes.jsonl"):
        assert (run1 / name).read_bytes() == (run2 / name).read_bytes()


def test_all_outcome_types_present(tmp_path):
    _, _, outcomes = generate_all(tmp_path)
    results = {o["result"] for o in outcomes}
    assert results == {"hired", "interview", "rejected"}


def test_outcomes_reference_real_ids(tmp_path):
    candidates, jobs, outcomes = generate_all(tmp_path)
    cand_ids = {c["candidate_id"] for c in candidates}
    job_ids = {j["job_id"] for j in jobs}
    for o in outcomes:
        assert o["candidate_id"] in cand_ids
        assert o["job_id"] in job_ids