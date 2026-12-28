import pytest

from src.matcher.ranking.metrics import precision_at_k, ndcg_at_k


def test_precision_all_relevant():
    assert precision_at_k([3, 3, 3, 3, 3], 5) == 1.0


def test_ndcg_perfect_order_is_one():
    assert ndcg_at_k([3, 2, 0], 10) == pytest.approx(1.0)


def test_ndcg_worse_order_is_lower():
    assert ndcg_at_k([0, 2, 3], 10) < ndcg_at_k([3, 2, 0], 10)


def test_ndcg_all_zero_labels():
    assert ndcg_at_k([0, 0, 0], 10) == 0.0