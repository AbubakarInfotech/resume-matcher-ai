import math


def precision_at_k(labels: list, k: int, threshold: int = 2) -> float:
    """Calculate the proportion of relevant results in the top k."""

    if k <= 0:
        raise ValueError("k must be greater than zero")

    top = labels[:k]
    relevant = [label for label in top if label >= threshold]

    return len(relevant) / k


def dcg(labels: list, k: int) -> float:
    """Calculate DCG using exponential relevance gain."""

    if k <= 0:
        raise ValueError("k must be greater than zero")

    total = 0.0

    for rank, relevance in enumerate(labels[:k], start=1):
        gain = (2 ** relevance) - 1
        discount = math.log2(rank + 1)
        total += gain / discount

    return total


def ndcg_at_k(labels: list, k: int) -> float:
    """Calculate Normalized Discounted Cumulative Gain."""

    ideal_labels = sorted(labels, reverse=True)

    ideal_dcg = dcg(ideal_labels, k)

    if ideal_dcg == 0:
        return 0.0

    return dcg(labels, k) / ideal_dcg