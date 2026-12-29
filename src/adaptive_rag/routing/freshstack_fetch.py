"""Fetch only the two pinned LangChain parquet files and small official sources."""

import argparse
import urllib.request

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.freshstack_data import ROOT, save

FILES = {
    "queries": (
        "freshstack/queries-oct-2024",
        "langchain/test-00000-of-00001.parquet",
        661304,
        "319effb837de2f3cd8c6bda5d07a406db44ae2486f5239a0f145ca3eef71ac45",
    ),
    "corpus": (
        "freshstack/corpus-oct-2024",
        "langchain/train-00000-of-00001.parquet",
        70930374,
        "f1e63bf897f30062704cd77b22a4c4961ea74824c0511c17e20098f4f203fa52",
    ),
}
CODE_REVISION = "a1c8c45bb8e6b0d5ec2b61852977b67207f0c9d4"


def fetch():
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    assert sum(v[2] for v in FILES.values()) < plan["download_limit_bytes"]
    for name, (repo, filename, size, sha) in FILES.items():
        path = ROOT / f"raw/{name}.parquet"
        if path.exists():
            if file_hash(path) != sha:
                raise ValueError("Existing raw parquet hash mismatch; refusing overwrite")
            continue
        url = f"https://huggingface.co/datasets/{repo}/resolve/{plan['dataset_revisions'][name]}/{filename}"
        for attempt in range(3):
            try:
                request = urllib.request.Request(
                    url, headers={"User-Agent": "AdaptiveRAG-FreshStack-Research"}
                )
                temporary = path.with_suffix(".part")
                temporary.parent.mkdir(parents=True, exist_ok=True)
                with (
                    urllib.request.urlopen(request, timeout=90) as incoming,
                    temporary.open("wb") as out,
                ):
                    count = 0
                    while block := incoming.read(1024**2):
                        count += len(block)
                        if count > size:
                            raise ValueError("Download exceeds pinned size")
                        out.write(block)
                if count != size or file_hash(temporary) != sha:
                    raise ValueError("Pinned raw data hash mismatch")
                temporary.replace(path)
                break
            except Exception:
                if attempt == 2:
                    raise
    for name in [
        "LICENSE",
        "freshstack/datasets/data_loader.py",
        "freshstack/retrieval/metrics.py",
        "freshstack/retrieval/evaluation.py",
    ]:
        path = ROOT / "official" / name.split("/")[-1]
        if path.exists():
            continue
        url = f"https://raw.githubusercontent.com/fresh-stack/freshstack/{CODE_REVISION}/{name}"
        with urllib.request.urlopen(url, timeout=30) as f:
            data = f.read(1024**2)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    save(
        ROOT / "manifests/fetch_verification.json",
        {
            "raw_files": {
                k: {"bytes": size, "sha256": sha} for k, (_, _, size, sha) in FILES.items()
            },
            "code_revision": CODE_REVISION,
            "other_domains_fetched": False,
        },
    )
    print("Pinned LangChain files available and hashes verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if not args.download:
        parser.error("Explicit --download required; no network calls by default")
    fetch()
