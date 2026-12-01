


def ac_at_k(ranking: list[str], truth: str, k: int) -> float:
    """1 if the true root cause is in the top k, else 0."""
    return float(truth in ranking[:k])


def avg_at_k(ranking: list[str], truth: str, k: int = 5) -> float:
    """Average of AC@1 ... AC@k (rewards finding it early)."""
    return sum(ac_at_k(ranking, truth, i) for i in range(1, k + 1)) / k