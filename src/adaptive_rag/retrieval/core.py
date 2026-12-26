"""Deterministic ranking, technical BM25 and exact normalized dense search."""

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Protocol

import numpy as np

STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
TOKEN_PATTERN = re.compile(r"--?[\w][\w-]*|[\w]+(?:[./:-][\w]+)*", re.UNICODE)


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    score: float


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> np.ndarray: ...


class Reranker(Protocol):
    def score(self, query: str, passages: list[str]) -> list[float]: ...


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.casefold())


def rank(ids: list[str], scores, k: int) -> list[Hit]:
    if type(k) is not int or k < 1:
        raise ValueError("Ranking depth must be a positive integer")
    values = np.asarray(scores, dtype=np.float64)
    if values.shape != (len(ids),) or not np.isfinite(values).all():
        raise ValueError("Score length/shape mismatch or non-finite score")
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate ranking chunk IDs")
    return sorted(
        (Hit(i, float(s)) for i, s in zip(ids, values, strict=True)),
        key=lambda hit: (-hit.score, hit.chunk_id),
    )[:k]


def normalized(vectors) -> np.ndarray:
    matrix = np.asarray(vectors, dtype=np.float32)
    if matrix.ndim != 2 or not np.isfinite(matrix).all():
        raise ValueError("Embeddings must be a finite two-dimensional matrix")
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(lengths == 0) or not np.isfinite(lengths).all():
        raise ValueError("Zero-length or overflowing embedding")
    return matrix / lengths


class BM25:
    """Okapi BM25 with log(1+(N-df+.5)/(df+.5)); no IDF flooring heuristics."""

    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        if not chunks or k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("BM25 needs a nonempty corpus and valid k1/b")
        self.ids = [row["chunk_id"] for row in chunks]
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("Duplicate corpus chunk IDs")
        self.k1, self.b = k1, b
        self.lengths = []
        self.postings = defaultdict(list)
        for i, row in enumerate(chunks):
            terms = tokenize(row["text"])
            self.lengths.append(len(terms))
            for term, count in Counter(terms).items():
                self.postings[term].append((i, count))
        self.average_length = sum(self.lengths) / len(self.lengths)

    def search(self, query: str, k: int) -> list[Hit]:
        scores = np.zeros(len(self.ids), dtype=np.float64)
        for term, query_count in Counter(tokenize(query)).items():
            entries = self.postings.get(term, [])
            if not entries:
                continue
            idf = math.log1p((len(self.ids) - len(entries) + 0.5) / (len(entries) + 0.5))
            for index, frequency in entries:
                length_ratio = self.lengths[index] / self.average_length
                denominator = frequency + self.k1 * (1 - self.b + self.b * length_ratio)
                scores[index] += query_count * idf * frequency * (self.k1 + 1) / denominator
        return rank(self.ids, scores, k)

    def state(self) -> dict:
        return {
            "ids": self.ids,
            "k1": self.k1,
            "b": self.b,
            "lengths": self.lengths,
            "average_length": self.average_length,
            "postings": dict(self.postings),
        }

    @classmethod
    def from_state(cls, state: dict):
        model = cls.__new__(cls)
        model.ids = state["ids"]
        model.k1, model.b = state["k1"], state["b"]
        model.lengths, model.average_length = state["lengths"], state["average_length"]
        model.postings = state["postings"]
        return model


class Dense:
    def __init__(self, ids: list[str], embeddings: np.ndarray, encoder: Encoder):
        self.ids, self.encoder = ids, encoder
        self.embeddings = normalized(embeddings)
        if not ids or len(ids) != len(self.embeddings) or len(set(ids)) != len(ids):
            raise ValueError("Dense index IDs and embeddings differ")

    def search(self, query: str, k: int) -> list[Hit]:
        vector = normalized(self.encoder.encode([query]))
        if vector.shape != (1, self.embeddings.shape[1]):
            raise ValueError("Query embedding dimension mismatch")
        return rank(self.ids, self.embeddings @ vector[0], k)


def reciprocal_rank_fusion(rankings: list[list[Hit]], constant: int = 60) -> list[Hit]:
    if type(constant) is not int or constant < 1:
        raise ValueError("RRF constant must be positive")
    scores = defaultdict(float)
    for ranking in rankings:
        seen = set()
        for position, hit in enumerate(ranking, 1):
            if hit.chunk_id in seen:
                raise ValueError("Duplicate chunk within RRF input list")
            seen.add(hit.chunk_id)
            scores[hit.chunk_id] += 1 / (constant + position)
    return rank(list(scores), list(scores.values()), max(1, len(scores)))


class RetrievalSuite:
    def __init__(
        self,
        chunks: list[dict],
        bm25: BM25,
        dense: Dense | None,
        reranker: Reranker | None,
        config: dict,
    ):
        self.chunks = {row["chunk_id"]: row["text"] for row in chunks}
        if len(self.chunks) != len(chunks) or set(bm25.ids) != set(self.chunks):
            raise ValueError("BM25 and shared corpus IDs differ")
        if dense is not None and set(dense.ids) != set(self.chunks):
            raise ValueError("Dense and shared corpus IDs differ")
        self.bm25, self.dense, self.reranker, self.config = bm25, dense, reranker, config

    def search(self, query: str, strategy: str, k: int = 10) -> tuple[list[Hit], dict]:
        if type(k) is not int or k < 1:
            raise ValueError("Ranking depth must be positive")
        if not query.strip() or strategy not in STRATEGIES:
            raise ValueError("Nonempty query and known strategy required")
        depth = self.config["candidate_depth_per_backend"]
        if k > depth:
            raise ValueError("Saved depth must not exceed common backend candidate depth")
        if strategy == "bm25":
            return self.bm25.search(query, depth)[:k], {"reranked": 0}
        if self.dense is None:
            raise ValueError("Dense model/index is unavailable")
        dense = self.dense.search(query, depth)  # Query embedding is never replayed from cache.
        if strategy == "dense":
            return dense[:k], {"reranked": 0}
        sparse = self.bm25.search(query, depth)
        fused = reciprocal_rank_fusion([sparse, dense], self.config["rrf_constant"])
        if strategy == "hybrid_rrf":
            return fused[:k], {"candidate_union": len(fused), "reranked": 0}
        if self.reranker is None:
            raise ValueError("Reranker is unavailable")
        candidates = fused[: self.config["rerank_candidate_depth"]]
        ids = [hit.chunk_id for hit in candidates]
        scores = self.reranker.score(query, [self.chunks[chunk_id] for chunk_id in ids])
        return rank(ids, scores, k), {"candidate_union": len(fused), "reranked": len(ids)}
