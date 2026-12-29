"""Frozen post-probe inference: caller must actually execute and pay for probe."""

import joblib
import numpy as np

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.benefit432b import route
from adaptive_rag.routing.features import load_tokenizer, technical
from adaptive_rag.routing.probe433 import RIDGE, ROOT, extract


class ProbeRouter:
    def __init__(self, family="P2", root=ROOT):
        if family not in ("P1", "P2"):
            raise ValueError("Only registered P1/P2")
        self.family = family
        depth, self.threshold = read_json(root / "final_policy.json")["selected"][family]
        folder = root / "fits/full_train/0" / f"{family}_{depth}"
        self.models = [joblib.load(folder / f"head{s}.joblib") for s in range(3)]
        self.transform = (
            joblib.load(RIDGE / "fits/full_train/0/A2_transform.joblib") if family == "P2" else None
        )
        self.tokenizer = load_tokenizer() if family == "P2" else None

    def predict(self, probe_rankings, texts=None, embeddings=None):
        x = np.stack([extract(r) for r in probe_rankings])
        if self.family == "P2":
            if texts is None or len(texts) != len(x) or any(not isinstance(t, str) for t in texts):
                raise ValueError("Matching query strings required")
            vectors = np.asarray(embeddings)
            if vectors.shape != (len(x), 1024) or not np.isfinite(vectors).all():
                raise ValueError("Matching frozen query embeddings required")
            count = [
                len(t) for t in self.tokenizer(texts, padding=False, truncation=False)["input_ids"]
            ]
            raw = np.array([technical(t, n) for t, n in zip(texts, count, strict=True)])
            x = np.hstack([self.transform.transform(raw), vectors, x])
        predicted = np.column_stack([m.predict(x) for m in self.models])
        choices = route(predicted, self.threshold)
        return {"strategy_indices": choices, "advantage": predicted}
