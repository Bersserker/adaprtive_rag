"""Query-only inference from registered final nonlinear/benefit-risk artifacts."""

import joblib
import numpy as np

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.benefit432b import ROOT, expanded_probability, label_key, route, utility
from adaptive_rag.routing.data import STRATEGIES
from adaptive_rag.routing.features import load_tokenizer, technical


class AdvantageRouter:
    def __init__(self, family="B1", root=ROOT):
        if family not in ("B1", "C1"):
            raise ValueError("Only registered B1/C1 allowed")
        self.family = family
        self.parameter, self.threshold = read_json(root / "final_policy.json")["selected"][family]
        folder = root / "fits/full_train/0"
        self.states = [
            joblib.load(folder / label_key(family, self.parameter) / f"head{s}.joblib")
            for s in range(3)
        ]
        self.transformer = joblib.load(root / "final_transform.joblib")
        stats = read_json(folder / "fold.json")["conditional_stats"]
        self.gain, self.loss = np.array(stats["gain"]), np.array(stats["loss"])
        self.tokenizer = load_tokenizer()

    def predict(self, texts, embeddings):
        vectors = np.asarray(embeddings)
        if not texts or any(not isinstance(t, str) for t in texts):
            raise ValueError("Query text strings required")
        if vectors.shape != (len(texts), 1024) or not np.isfinite(vectors).all():
            raise ValueError("Matching frozen BGE1024 query embeddings required")
        lengths = [
            len(t) for t in self.tokenizer(texts, padding=False, truncation=False)["input_ids"]
        ]
        raw = np.array([technical(t, n) for t, n in zip(texts, lengths, strict=True)])
        x = np.hstack([self.transformer.transform(raw), vectors])
        probabilities = None
        if self.family == "B1":
            predicted = np.column_stack([state["model"].predict(x) for state in self.states])
        else:
            probabilities = np.stack(
                [
                    expanded_probability(state["model"], x, state["constant_class"])
                    for state in self.states
                ],
                axis=1,
            )
            predicted = utility(probabilities, self.gain, self.loss)
        choices = route(predicted, self.threshold)
        return {
            "strategies": [STRATEGIES[i] for i in choices],
            "advantage": predicted,
            "outcome_probabilities": probabilities,
        }
