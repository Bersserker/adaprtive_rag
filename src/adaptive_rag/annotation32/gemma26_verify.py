"""Independent Python-count verification; does not import the primary metric function."""

import argparse
import csv
import math
from pathlib import Path

from adaptive_rag.annotation32.gemma26_eval import HUMAN, HUMAN_HASH, MODELS
from adaptive_rag.annotation32.gemma26_run import ROOT
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, timestamp


def verify(root=ROOT):
    report = read_json(root / "evaluation/metrics.json")
    with (root / "evaluation/per_item_predictions.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    checks = 0
    for scale, k in [("A", 4), ("B", 3), ("C", 2)]:
        for model in MODELS:
            pairs = [
                (int(r["human_" + scale]), int(r[model + "_" + scale]))
                for r in rows
                if r[model + "_" + scale] != ""
            ]
            matrix = [
                [sum(a == i and b == j for a, b in pairs) for j in range(k)] for i in range(k)
            ]
            r = report["scales"][scale]["available"][model]["metrics"]
            n = len(pairs)
            assert matrix == r["confusion_matrix"] and n == r["n"]
            supports = [sum(row) for row in matrix]
            pred = [sum(matrix[i][j] for i in range(k)) for j in range(k)]
            f1 = [
                2 * matrix[i][i] / (supports[i] + pred[i]) if supports[i] + pred[i] else 0
                for i in range(k)
            ]
            accuracy = sum(matrix[i][i] for i in range(k)) / n
            expected = sum(supports[i] * pred[i] for i in range(k)) / n**2
            kappa = (accuracy - expected) / (1 - expected) if expected != 1 else None
            qden = sum((i - j) ** 2 * supports[i] * pred[j] / n for i in range(k) for j in range(k))
            qwk = (
                1 - sum((i - j) ** 2 * matrix[i][j] for i in range(k) for j in range(k)) / qden
                if qden and scale != "C"
                else None
            )
            computed = {
                "accuracy": accuracy,
                "macro_f1": sum(f1) / k,
                "weighted_f1": sum(f1[i] * supports[i] for i in range(k)) / n,
                "cohens_kappa": kappa,
                "quadratic_weighted_kappa": qwk,
                "mean_absolute_error": sum(abs(a - b) for a, b in pairs) / n,
            }
            for name, value in computed.items():
                assert (
                    value is None
                    and r[name] is None
                    or value is not None
                    and math.isclose(value, r[name], abs_tol=1e-12)
                ), (scale, model, name)
                checks += 1
    baseline = read_json(root / "manifests/preservation.json")
    changed = [
        name
        for name, h in baseline.items()
        if not Path(name).exists() or file_hash(Path(name)) != h
    ]
    assert file_hash(HUMAN) == HUMAN_HASH
    sources = read_json(root / "manifests/evaluation_manifest.json")["source_files_sha256"]
    assert all(file_hash(Path(p)) == h for p, h in sources.items())
    result = {
        "checked_at": timestamp(),
        "independent_metric_checks": checks,
        "matrices_verified": 18,
        "source_files_verified": len(sources),
        "prior_files_checked": len(baseline),
        "prior_changed_files": changed,
        "human_export_unchanged": True,
        "independent_method": "pure Python counts, no import of primary metrics",
        "audit_access": False,
        "generation_calls": 0,
    }
    atomic_json(root / "manifests/independent_verification.json", result)
    if changed:
        raise ValueError("Pre-existing protected files changed; inspect verification")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    print(verify(p.parse_args().root))
