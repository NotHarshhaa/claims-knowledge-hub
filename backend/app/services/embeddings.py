"""Turns text into vectors for semantic search."""

import math
from functools import lru_cache
from typing import Protocol
from zlib import crc32

from app.core.config import get_settings
from app.retrieval.text import tokenize
from app.services.llm import gemini_http_options

Vector = list[float]


class Embedder(Protocol):
    model: str

    def embed_documents(self, texts: list[str]) -> list[Vector]: ...
    def embed_query(self, text: str) -> Vector: ...


def normalize(vector: Vector) -> Vector:
    length = math.sqrt(sum(value * value for value in vector))
    return [value / length for value in vector] if length else vector


class HashingEmbedder:
    """Hashes words and word pairs into a fixed-size vector.

    It needs no API key and always gives the same result, but it only sees shared
    wording. It does not know that "car" and "vehicle" mean the same thing.
    """

    def __init__(self, dimensions: int):
        self.dimensions = dimensions
        self.model = f"hashing-{dimensions}"

    def embed_query(self, text: str) -> Vector:
        tokens = tokenize(text)
        vector = [0.0] * self.dimensions
        pairs = [f"{first} {second}" for first, second in zip(tokens, tokens[1:], strict=False)]
        for features, weight in ((tokens, 1.0), (pairs, 0.5)):
            for feature in features:
                digest = crc32(feature.encode())
                sign = 1.0 if digest & 1 else -1.0
                vector[(digest >> 1) % self.dimensions] += sign * weight
        return normalize(vector)

    def embed_documents(self, texts: list[str]) -> list[Vector]:
        return [self.embed_query(text) for text in texts]


class GeminiEmbedder:
    BATCH_SIZE = 50

    def __init__(self) -> None:
        from google import genai
        from google.genai import types

        settings = get_settings()
        self._types = types
        self._name = settings.gemini_embedding_model
        self._dimensions = settings.embedding_dimensions
        self.model = f"{self._name}-{self._dimensions}"
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=gemini_http_options(types, settings),
        )

    def _embed(self, texts: list[str]) -> list[Vector]:
        vectors: list[Vector] = []
        for start in range(0, len(texts), self.BATCH_SIZE):
            batch = texts[start : start + self.BATCH_SIZE]
            response = self._client.models.embed_content(
                model=self._name,
                # One Content per text. A plain list of strings gives one combined vector.
                contents=[
                    self._types.Content(parts=[self._types.Part.from_text(text=text)])
                    for text in batch
                ],
                config=self._types.EmbedContentConfig(output_dimensionality=self._dimensions),
            )
            embeddings = response.embeddings or []
            if len(embeddings) != len(batch):
                raise RuntimeError(f"Expected {len(batch)} embeddings, got {len(embeddings)}.")
            vectors += [normalize(embedding.values) for embedding in embeddings]
        return vectors

    # gemini-embedding-2 takes the retrieval task as a text prefix, not a parameter.
    def embed_documents(self, texts: list[str]) -> list[Vector]:
        return self._embed([f"title: none | text: {text}" for text in texts])

    def embed_query(self, text: str) -> Vector:
        return self._embed([f"task: search result | query: {text}"])[0]


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    if settings.embedding_provider == "gemini":
        return GeminiEmbedder()
    return HashingEmbedder(settings.embedding_dimensions)
