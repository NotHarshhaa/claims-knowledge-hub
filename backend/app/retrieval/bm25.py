"""Okapi BM25 keyword scoring."""

import math
from collections import Counter
from functools import lru_cache

from app.retrieval.text import tokenize


@lru_cache(maxsize=50_000)
def _term_counts(document: str) -> Counter[str]:
    """Reading the words is the slow part, and a passage's words never change."""
    return Counter(tokenize(document))


class BM25Index:
    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._term_counts = [_term_counts(document) for document in documents]
        self._lengths = [sum(counts.values()) for counts in self._term_counts]
        self._average_length = sum(self._lengths) / len(documents) if documents else 0.0
        self._document_frequency = Counter(term for counts in self._term_counts for term in counts)

    def _idf(self, term: str) -> float:
        total, containing = len(self._term_counts), self._document_frequency[term]
        return math.log(1 + (total - containing + 0.5) / (containing + 0.5))

    def scores(self, query: str) -> list[float]:
        """Score every document from 0 to 1.

        Raw BM25 has no fixed range. Dividing by the highest score this query could reach
        makes "nothing here is close" visible, which ranking alone would hide.
        """
        terms = set(tokenize(query))
        ceiling = sum(self._idf(term) * (self.k1 + 1) for term in terms)
        if not ceiling or not self._average_length:
            return [0.0] * len(self._term_counts)

        results = []
        for counts, length in zip(self._term_counts, self._lengths, strict=True):
            score = 0.0
            length_factor = self.k1 * (1 - self.b + self.b * length / self._average_length)
            for term in terms & counts.keys():
                frequency = counts[term]
                score += self._idf(term) * frequency * (self.k1 + 1) / (frequency + length_factor)
            results.append(score / ceiling)
        return results
