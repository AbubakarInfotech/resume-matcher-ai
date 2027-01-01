import json
from pathlib import Path

from src.matcher.ranking.hybrid_matcher import rank
from src.matcher.ranking.metrics import (
    ndcg_at_k,
    precision_at_k,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = PROJECT_ROOT / "data" / "golden_set.json"


def test_golden_set_ranking_metrics():
    with open(GOLDEN_PATH, encoding="utf-8") as file:
        dataset = json.load(file)

    job = dataset["job"]
    resumes = dataset["resumes"]

    ranked_results = []

    for resume in resumes:
        result = rank(
            resume["text"],
            resume["years"],
            job,
        )

        ranked_results.append({
            "id": resume["id"],
            "score": result["score"],
            "label": resume["label"],
        })

    ranked_results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    labels = [
        item["label"]
        for item in ranked_results
    ]

    ndcg = ndcg_at_k(labels, 10)
    precision = precision_at_k(labels, 5)

    assert ndcg >= 0.80, f"NDCG@10 too low: {ndcg:.4f}"
    assert precision >= 0.75, (
        f"Precision@5 too low: {precision:.4f}"
    )