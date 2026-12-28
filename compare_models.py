import json

from src.matcher.ranking.hybrid_matcher import rank, baseline_score
from src.matcher.ranking.metrics import precision_at_k, ndcg_at_k

K = 5

with open("data/golden_set.json", encoding="utf-8") as f:
    data = json.load(f)

job = data["job"]
resumes = data["resumes"]


def labels_in_ranked_order(pairs):
    """pairs: (score, label) ki list. Score ke hisaab se bade se chhota, phir sirf labels."""
    ranked = sorted(pairs, key=lambda x: x[0], reverse=True)
    return [label for _, label in ranked]


baseline = [(baseline_score(r["text"], job), r["label"]) for r in resumes]
hybrid = [(rank(r["text"], r["years"], job)["score"], r["label"]) for r in resumes]

for name, pairs in [("Baseline", baseline), ("Hybrid", hybrid)]:
    labels = labels_in_ranked_order(pairs)
    print(name, "labels in ranked order:", labels)
    print("  Precision@K:", precision_at_k(labels, K))
    print("  NDCG@10:", ndcg_at_k(labels, 10))