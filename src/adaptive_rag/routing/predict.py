"""Load a registered policy; route query text only, with optional local frozen BGE."""

import argparse
import json

import joblib

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.data import ROOT
from adaptive_rag.routing.policies import random_route, rule


def load_policy(name):
    config = read_json(ROOT / "models/policy_registry.json")[name]
    if config["kind"] != "learned":
        return config, None
    router = joblib.load(ROOT / config["model"])
    router.epsilon, router.costs = config["epsilon"], config["costs"]
    return config, router


def predict(name, text):
    config, router = load_policy(name)
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Query text string required")
    if config["kind"] == "constant":
        return config["strategy"]
    if config["kind"] == "rule":
        return rule(text)
    if config["kind"] == "random":
        return random_route(text, config["seed"])
    vector = None
    if router.mode in ("embedding", "embedding+technical", "all"):
        from pathlib import Path

        from adaptive_rag.retrieval.adapters import TorchRuntime, TransformerEncoder
        from adaptive_rag.retrieval.models import local_paths, manifest

        cfg = read_json(ROOT / "plans/STAGE4_1_PLAN.json")["retrieval_configuration"]
        models = manifest(Path(cfg["model_manifest"]))
        paths = local_paths(models, Path(cfg["model_directory"]), {cfg["embedding"]["id"]})
        runtime = TorchRuntime(cfg)
        encoder = TransformerEncoder(paths[cfg["embedding"]["id"]], cfg["embedding"], runtime)
        vector = encoder.encode([text])
    return router.predict([text], vector)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", default="ridge_all")
    parser.add_argument("--query", required=True)
    args = parser.parse_args()
    print(json.dumps({"selected_strategy": predict(args.policy, args.query)}))


if __name__ == "__main__":
    main()
