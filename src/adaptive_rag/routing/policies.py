"""Query-only classification, expected-quality and epsilon policies."""

import hashlib
import re

import numpy as np

from adaptive_rag.routing.data import STRATEGIES


def rule(text):
    if re.search(
        r"\b(kubectl|kubeadm|helm|docker|curl|crictl|kustomize)\b|--[\w-]+|"
        r"\b(?:yaml|json)\b|(?:/[\w.-]+){2,}|https?://",
        text,
        re.I,
    ):
        return "bm25"
    if re.search(r"\b(compare|difference|error|failed|troubleshoot)\b", text, re.I):
        return "hybrid_rerank"
    return "dense"


def random_route(text, seed):
    digest = hashlib.sha256((str(seed) + "\0" + text).encode("utf-8")).digest()
    return STRATEGIES[int.from_bytes(digest[:8], "big") % 4]


def epsilon_choose(predicted, costs, epsilon):
    predicted = np.asarray(predicted, dtype=float)
    costs = np.asarray(costs, dtype=float)
    if predicted.shape != (4,) or costs.shape != (4,) or not np.isfinite(predicted).all():
        raise ValueError("Four finite query-only predictions/costs required")
    if epsilon < 0 or not np.isfinite(costs).all() or np.any(costs < 0):
        raise ValueError("Invalid epsilon or fixed training costs")
    eligible = [i for i in range(4) if predicted[i] >= max(predicted) - epsilon - 1e-12]
    return STRATEGIES[min(eligible, key=lambda i: (costs[i], i))]


class Router:
    def __init__(self, bank, model, mode, kind, costs=None, epsilon=None):
        self.bank, self.model, self.mode, self.kind = bank, model, mode, kind
        self.costs, self.epsilon = costs, epsilon

    def predict(self, texts, query_embeddings=None):
        if any(not isinstance(t, str) for t in texts):
            raise TypeError("Inference accepts only query strings")
        x = self.bank.transform(texts, query_embeddings, self.mode)
        if self.kind == "boost_classifier" or self.kind == "boost_regression":
            x = x.toarray()
        predicted = self.model.predict(x)
        if self.kind in ("classifier", "boost_classifier"):
            return [STRATEGIES[int(v)] for v in predicted]
        predicted = np.clip(np.asarray(predicted), 0, 1)
        if self.epsilon is None:
            return [STRATEGIES[int(np.argmax(p))] for p in predicted]
        return [epsilon_choose(p, self.costs, self.epsilon) for p in predicted]
