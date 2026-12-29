"""Complete the three registered full-Train fits without an empty evaluation call."""

import sys
import time

import joblib
import numpy as np
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.robust432 import (
    ROOT,
    TechnicalTransform,
    TextBank,
    inputs,
    matrix,
    save,
    verify_registration,
)


def run():
    verify_registration()
    # The registered CLI created __main__-named preprocessing pickles. Convert
    # serialization paths only; no fit or parameter/value changes.
    sys.modules["__main__"].TextBank = TextBank
    sys.modules["__main__"].TechnicalTransform = TechnicalTransform
    for path in (ROOT / "fits").rglob("*.joblib"):
        if path.name == "text.joblib" or "_transform.joblib" in path.name:
            obj = joblib.load(path)
            if obj.__class__.__module__ == "__main__":
                obj.__class__ = TextBank if path.name == "text.joblib" else TechnicalTransform
            joblib.dump(obj, path)
    qs, y, raw, vectors = inputs()
    logs = read_json(ROOT / "selections/final.json")
    folder = ROOT / "fits/full_train/0"
    bank = joblib.load(folder / "text.joblib")
    text = bank.transform([q["query_text"] for q in qs])
    save(
        ROOT / "implementation_erratum.json",
        {
            "timestamp": timestamp(),
            "error": "StandardScaler.transform rejects zero heldout rows for full-Train final fit",
            "correction": "No empty evaluation transform; fit only three preregistered full-Train models",
            "method_changed": False,
            "outer_predictions_changed": False,
            "registered_code_preserved": True,
            "new_source_sha256": file_hash(__import__("pathlib").Path(__file__)),
            "prior_completed_fits": 87,
        },
    )
    for variant in ("A0", "A1", "A2"):
        alpha = 10.0 if variant == "A0" else float(logs[variant]["selected"].split(":")[1])
        transform = TechnicalTransform(variant).fit(raw)
        joblib.dump(transform, folder / f"{variant}_transform.joblib")
        x = matrix(text, transform.transform(raw), vectors)
        path = folder / f"{variant}_{alpha}.joblib"
        started = time.monotonic()
        if path.exists():
            model = joblib.load(path)
        else:
            model = Ridge(alpha=alpha, solver="lsqr", tol=1e-4, fit_intercept=True).fit(x, y)
            joblib.dump(model, path)
        np.save(folder / f"{variant}_{alpha}_heldout.npy", np.empty((0, 4)))
        save(
            folder / f"{variant}_{alpha}.json",
            {
                "fit_indices": list(range(len(qs))),
                "heldout_indices": [],
                "model_sha256": file_hash(path),
                "shape": list(x.shape),
                "seconds_current_pass": time.monotonic() - started,
                "created_at": timestamp(),
            },
        )
    bv, ba = logs["D1"]["base"].split(":")
    save(
        ROOT / "final_policy.json",
        {
            "A1_alpha": float(logs["A1"]["selected"].split(":")[1]),
            "A2_alpha": float(logs["A2"]["selected"].split(":")[1]),
            "D1": {
                "base": bv,
                "alpha": float(ba),
                "train_quantile": logs["D1"]["threshold"].split(":")[1],
                "fallback": "hybrid_rerank",
            },
            "output": "clip[0,1] then first argmax",
            "deployment_approved": False,
        },
    )
    save(
        ROOT / "status.json",
        {
            "stage": "fits_completed",
            "ridge_fits": len(list((ROOT / "fits").rglob("A[012]_*.json"))),
            "timestamp": timestamp(),
        },
    )


if __name__ == "__main__":
    with threadpool_limits(limits=4):
        run()
