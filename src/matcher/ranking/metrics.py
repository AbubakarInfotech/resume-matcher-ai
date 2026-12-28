

import math

def precision_at_k(labels: list, k: int, threshold: int = 2) -> float:
    """Top k mein se kitne results achhe hain."""
    top = labels[:k]
    relevant = [x for x in top if x >= threshold]
    return len(relevant) / k


def dcg(labels: list, k: int) -> float:
    """Discounted Cumulative Gain."""
    total = 0.0
    for i, label in enumerate(labels[:k], start=1):
        total += label / math.log2(i + 1)
    return total


def ndcg_at_k(labels: list, k: int) -> float:
    """Normalized Discounted Cumulative Gain."""
    ideal = sorted(labels, reverse=True)
    best = dcg(ideal, k)
    if best == 0:
        return 0.0
    return dcg(labels, k) / best