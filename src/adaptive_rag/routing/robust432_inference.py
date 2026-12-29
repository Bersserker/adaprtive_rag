"""Query-only loader for saved full-Train candidate artifacts, no quality inputs."""

import joblib
import numpy as np

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.data import STRATEGIES
from adaptive_rag.routing.features import load_tokenizer, technical
from adaptive_rag.routing.robust432 import ROOT, matrix, ood_distance, routes


class RobustRouter:
    def __init__(self, candidate="A2", root=ROOT):
        if candidate not in ("A0", "A1", "A2", "D1"):
            raise ValueError("Unknown registered candidate")
        self.candidate = candidate
        cfg = read_json(root / "final_policy.json")
        base = cfg["D1"]["base"] if candidate == "D1" else candidate
        alpha = (
            cfg["D1"]["alpha"]
            if candidate == "D1"
            else 10.0
            if base == "A0"
            else cfg[base + "_alpha"]
        )
        folder = root / "fits/full_train/0"
        self.bank = joblib.load(folder / "text.joblib")
        self.transformer = joblib.load(folder / (base + "_transform.joblib"))
        self.model = joblib.load(folder / f"{base}_{alpha}.joblib")
        self.ood = joblib.load(folder / "ood.joblib")
        self.cutoff = cfg["D1"]["train_quantile"]
        self.tokenizer = load_tokenizer()

    def predict(self, texts, embeddings):
        if not texts or any(not isinstance(t, str) for t in texts):
            raise ValueError("Nonempty list of query strings required")
        embeddings = np.asarray(embeddings)
        if embeddings.shape != (len(texts), 1024) or not np.isfinite(embeddings).all():
            raise ValueError("Frozen query embeddings required")
        counts = [
            len(t) for t in self.tokenizer(texts, padding=False, truncation=False)["input_ids"]
        ]
        raw = np.array([technical(t, n) for t, n in zip(texts, counts, strict=True)])
        x = matrix(self.bank.transform(texts), self.transformer.transform(raw), embeddings)
        predicted = self.model.predict(x)
        choice = routes(predicted)
        abstain = ood_distance(raw, self.ood) > self.ood[self.cutoff]
        if self.candidate == "D1":
            choice = np.where(abstain, 3, choice)
        return {
            "strategies": [STRATEGIES[i] for i in choice],
            "raw_predictions": predicted,
            "abstain": abstain if self.candidate == "D1" else np.zeros(len(texts), bool),
        }
