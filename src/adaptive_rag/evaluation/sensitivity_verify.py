"""Independent scalar replay of Stage 3.3; no primary retrieval scorer import."""

import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from adaptive_rag.annotation32.gemma26_eval import load
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp

ROOT = Path("artifacts/oracle_sensitivity")
STAGE3 = Path("artifacts/runs/stage3/stage3-1798322390567674881-a0862018")
ORDER = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
MAPS = {"A": [0, 1, 2, 3], "B": [0, 0, 1, 2], "C": [0, 0, 1, 1]}


def verify():
    m = read_json(ROOT / "metrics.json")
    scores = read_json(ROOT / "derived_query_scores.json")
    items, human, models, _, _, _, mapping, hashes = load()
    models.pop("majority")
    labels = {"human": human, **models}
    groups = defaultdict(list)
    for k in items:
        groups[mapping[k]["query_id"]].append(k)
    ranking = {
        (r["query_id"], r["strategy_id"]): sorted(r["items"], key=lambda x: x["rank"])[:5]
        for r in read_jsonl(STAGE3 / "pilot_rankings.jsonl")
        if r["query_id"] in groups
    }
    checks = 0

    def close(x, y):
        nonlocal checks
        assert math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12), (x, y)
        checks += 1

    # Rebuild complete pools, zero-IDCG sets and every nDCG cell from original judgments.
    for source, grades in labels.items():
        complete = [q for q in sorted(groups) if all(grades[k] is not None for k in groups[q])]
        assert complete == m["coverage"][source]["complete_queries"]
        for scale, transform in MAPS.items():
            name = source + ":" + scale
            eligible, zero = [], []
            for q in complete:
                pool = {mapping[k]["chunk_id"]: transform[grades[k]] for k in groups[q]}
                ideal = sorted([2**g - 1 for g in pool.values()], reverse=True)[:5]
                denominator = sum(v / math.log2(i + 2) for i, v in enumerate(ideal))
                if not denominator:
                    zero.append(q)
                    continue
                eligible.append(q)
                for strategy in ORDER:
                    numerator = sum(
                        (2 ** pool[r["chunk_id"]] - 1) / math.log2(i + 2)
                        for i, r in enumerate(ranking[q, strategy])
                    )
                    close(numerator / denominator, scores[name][q][strategy])
            assert eligible == sorted(scores[name])
            assert zero == m["coverage"][source]["scales"][scale]["zero_idcg_queries"]
    # Independent means and all-optimal counts (not deterministic choice counts).
    for name, rows in scores.items():
        r = m["sources"][name]
        assert r["queries"] == len(rows)
        if len(rows) < 2:
            assert r["status"] == "insufficient_coverage" and "gap" not in r
            continue
        oracle = [max(v.values()) for v in rows.values()]
        fixed = [v["hybrid_rerank"] for v in rows.values()]
        close(sum(oracle) / len(rows), r["oracle"])
        close(sum(fixed) / len(rows), r["fixed"])
        close(sum(x - y for x, y in zip(oracle, fixed, strict=True)) / len(rows), r["gap"])
        for s in ORDER:
            close(sum(v[s] for v in rows.values()) / len(rows), r["strategy_means"][s])
            count = sum(max(v.values()) - v[s] <= 1e-12 for v in rows.values())
            assert count == r["inclusive_optimal_wins"][s]
    # Paired comparisons: verify membership, signed deltas and regenerate bootstrap.
    for name, r in m["comparisons"].items():
        left, right = name.split("__vs__")
        membership = sorted(set(scores[left]) & set(scores[right]))
        assert membership == r["membership"]
        if len(membership) < 2:
            assert r["status"] == "insufficient_coverage"
            continue
        differences = [
            (max(scores[left][q].values()) - scores[left][q]["hybrid_rerank"])
            - (max(scores[right][q].values()) - scores[right][q]["hybrid_rerank"])
            for q in membership
        ]
        close(sum(differences) / len(differences), r["gap_delta_left_minus_right"])
        generator = np.random.default_rng(42)
        values = []
        for _ in range(2000):
            indices = generator.integers(0, len(membership), size=len(membership))
            values.append(sum(differences[i] for i in indices) / len(membership))
        interval = np.quantile(values, [0.025, 0.975], method="linear")
        for actual, expected in zip(interval, r["gap_delta_ci"], strict=True):
            close(float(actual), expected)
    for name, r in m["human_evaluated_regret"].items():
        if r["queries"] < 2:
            continue
        left, right = name.split("__vs__")
        regrets = []
        for q in r["membership"]:
            h, a = scores[left][q], scores[right][q]
            choice = next(s for s in ORDER if max(a.values()) - a[s] <= 1e-12)
            regrets.append(max(h.values()) - h[choice])
        close(sum(regrets) / len(regrets), r["regret"])
    # Calibration B/C copied metrics must still equal frozen previous evaluation.
    prior = Path("artifacts/annotation/stage32_gemma4_26b/evaluation/metrics.json")
    old = read_json(prior)
    for s in MAPS:
        assert m["calibration_v2"][s] == old["scales"][s]["available"]["gemma4_26b"]
    # Verify inputs, immutable originals and outputs/figure metadata.
    manifest = read_json(ROOT / "run_manifest.json")
    for path, digest in manifest["input_hashes"].items():
        assert file_hash(Path(path)) == digest, path
    preserved = read_json(ROOT / "preservation.json")
    for path, digest in preserved.items():
        assert file_hash(Path(path)) == digest, path
    figures = read_json(ROOT / "figures_manifest.json")
    for figure in figures:
        path = Path(figure["path"])
        assert file_hash(path) == figure["sha256"]
        if path.suffix == ".png":
            with Image.open(path) as image:
                assert all(abs(d - 300) < 0.1 for d in image.info["dpi"])
    result = {
        "status": "passed",
        "independent_scalar_checks": checks,
        "preserved_files": len(preserved),
        "figures": len(figures),
        "matched_comparisons": len(m["comparisons"]),
        "created_at": timestamp(),
        "code_sha256": file_hash(Path(__file__)),
    }
    atomic_json(ROOT / "independent_verification.json", result)
    print(result)


if __name__ == "__main__":
    verify()
