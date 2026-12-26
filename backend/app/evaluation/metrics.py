"""Ranking metrics. `relevant` maps claim IDs to a grade from 1 to 3."""

import math


def precision_at_k(ranked: list[str], relevant: dict[str, int], k: int) -> float:
    return sum(item in relevant for item in ranked[:k]) / k


def recall_at_k(ranked: list[str], relevant: dict[str, int], k: int) -> float:
    return sum(item in relevant for item in ranked[:k]) / len(relevant)


def reciprocal_rank(ranked: list[str], relevant: dict[str, int]) -> float:
    for rank, item in enumerate(ranked, start=1):
        if item in relevant:
            return 1 / rank
    return 0.0


def ndcg_at_k(ranked: list[str], relevant: dict[str, int], k: int) -> float:
    def gain(grades: list[int]) -> float:
        return sum((2**g - 1) / math.log2(rank + 1) for rank, g in enumerate(grades, start=1))

    ideal = gain(sorted(relevant.values(), reverse=True)[:k])
    return gain([relevant.get(item, 0) for item in ranked[:k]]) / ideal if ideal else 0.0
