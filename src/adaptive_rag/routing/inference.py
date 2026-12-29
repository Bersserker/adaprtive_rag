"""One query, one selected retrieval, reusable query embedding; no quality inputs."""

import threading
import time

import numpy as np


class OneQueryEncoder:
    def __init__(self, encoder, text, vector):
        self.encoder, self.text, self.vector = encoder, text, vector

    def encode(self, texts):
        if texts == [self.text]:
            return self.vector
        return self.encoder.encode(texts)


class RoutedRetriever:
    """Single suite guarded by a lock; no disk/query cache in online adapter."""

    def __init__(self, router, suite):
        self.router, self.suite = router, suite
        self.lock = threading.RLock()

    def search(self, query, k=10):
        if not isinstance(query, str) or not query.strip():
            raise ValueError("A query string is the only routing input")
        with self.lock:
            started = time.perf_counter()
            vectors = None
            semantic = self.router.mode in ("embedding", "embedding+technical", "all")
            encoder = self.suite.dense.encoder if self.suite.dense is not None else None
            if semantic:
                if encoder is None:
                    raise ValueError("BGE query encoder is required by this router")
                vectors = encoder.encode([query])
                if np.asarray(vectors).shape != (1, 1024):
                    raise ValueError("Wrong BGE query representation")
            strategy = self.router.predict([query], vectors)[0]
            router_ms = (time.perf_counter() - started) * 1000
            if vectors is not None:
                self.suite.dense.encoder = OneQueryEncoder(encoder, query, vectors)
            try:
                hits, trace = self.suite.search(query, strategy, k)
            finally:
                if vectors is not None:
                    self.suite.dense.encoder = encoder
            return hits, {
                **trace,
                "selected_strategy": strategy,
                "router_feature_ms_observed": router_ms,
                "feature_embedding": semantic,
                "embedding_reused": semantic and strategy != "bm25",
            }
