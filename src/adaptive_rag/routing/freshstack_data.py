"""Pinned FreshStack LangChain adapter, preserving judged chunks and unknowns."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp

ROOT = Path("artifacts/stage4_2b_freshstack")
STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def check_prior():
    for name, sha in read_json(ROOT / "plans/preservation.json").items():
        if file_hash(Path(name)) != sha:
            raise ValueError("Previous artifact changed: " + name)


def aggregate_judgments(query, corpus_ids):
    nuggets = query["nuggets"]
    seen = set()
    native = []
    positives = set()
    negatives = []
    pool = set()
    duplicates = 0
    for n in nuggets:
        nid = str(n["_id"])
        if nid in seen:
            raise ValueError("Duplicate nugget ID")
        seen.add(nid)
        pos, neg = set(n["relevant_corpus_ids"]), set(n["non_relevant_corpus_ids"])
        duplicates += (
            len(n["relevant_corpus_ids"]) - len(pos) + len(n["non_relevant_corpus_ids"]) - len(neg)
        )
        if pos & neg:
            raise ValueError("Contradictory nugget-document judgment")
        if (pos | neg) - corpus_ids:
            raise ValueError("Qrel references absent corpus ID")
        positives |= pos
        negatives.append(neg)
        pool |= pos | neg
        for rel, ids in [(1, pos), (0, neg)]:
            native.extend(
                {
                    "query_id": str(query["query_id"]),
                    "nugget_id": nid,
                    "corpus_id": cid,
                    "relevance": rel,
                    "annotation_source": "FreshStack published GPT-4o judgments",
                    "annotation_status": "published_nugget_judgment",
                }
                for cid in sorted(ids)
            )
    all_negative = set.intersection(*negatives) - positives if negatives else set()
    binary = []
    for cid in sorted(pool):
        rel = 1 if cid in positives else 0 if cid in all_negative else None
        binary.append(
            {
                "query_id": str(query["query_id"]),
                "corpus_id": cid,
                "relevance": rel,
                "annotation_source": "derived_published_nugget_qrels",
                "annotation_status": "positive_union"
                if rel == 1
                else "all_nuggets_negative"
                if rel == 0
                else "partially_judged_unknown",
            }
        )
    return native, binary, duplicates


def inference_query(query):
    return {
        "query_id": str(query["query_id"]),
        "query_text": query["query_title"] + " " + query["query_text"],
    }


def overlap(queries, chunks):
    import re

    def norm(text):
        return re.sub(r"\W+", " ", text.casefold()).strip()

    allowed = read_jsonl(Path("artifacts/stage4_1/datasets/train.jsonl")) + read_jsonl(
        Path("artifacts/stage4_1/datasets/validation.jsonl")
    )
    old_chunks = read_jsonl(Path("data/processed/dev_v1/chunks.jsonl"))
    old_queries = [
        (q["query_id"], norm(q["query_text"]), set(norm(q["query_text"]).split())) for q in allowed
    ]
    query_matches = []
    for q in queries:
        a = norm(q["query_text"])
        terms = set(a.split())
        for qid, b, other in old_queries:
            if a == b:
                query_matches.append(
                    {
                        "freshstack_id": q["query_id"],
                        "dataset_a_id": qid,
                        "kind": "normalized_exact",
                        "jaccard": 1.0,
                    }
                )
            elif (
                min(len(terms), len(other)) >= 5
                and min(len(terms), len(other)) / max(len(terms), len(other)) >= 0.85
            ):
                jac = len(terms & other) / len(terms | other)
                if jac >= 0.85:
                    query_matches.append(
                        {
                            "freshstack_id": q["query_id"],
                            "dataset_a_id": qid,
                            "kind": "token_jaccard_ge_.85",
                            "jaccard": jac,
                        }
                    )
    exact = defaultdict(list)
    prefix = defaultdict(set)
    old = {}
    for c in old_chunks:
        text = norm(c["text"])
        old[c["chunk_id"]] = text
        exact[text_hash(text)].append(c["chunk_id"])
        if len(text) >= 120:
            prefix[("start", text[:120])].add(c["chunk_id"])
            prefix[("end", text[-120:])].add(c["chunk_id"])
    corpus_matches = []
    for c in chunks:
        text = norm(c["text"])
        same = set(exact.get(text_hash(text), []))
        for cid in same:
            corpus_matches.append(
                {"freshstack_id": c["chunk_id"], "dataset_a_id": cid, "kind": "normalized_exact"}
            )
        candidates = (
            prefix.get(("start", text[:120]), set()) | prefix.get(("end", text[-120:]), set())
        ) - same
        a = set(text.split())
        for cid in sorted(candidates):
            b = set(old[cid].split())
            jac = len(a & b) / max(1, len(a | b))
            if jac >= 0.85:
                corpus_matches.append(
                    {
                        "freshstack_id": c["chunk_id"],
                        "dataset_a_id": cid,
                        "kind": "prefix_suffix_candidate_jaccard_ge_.85",
                    }
                )
    return {
        "query_matches": query_matches,
        "corpus_matches": corpus_matches,
        "query_comparisons": len(queries) * len(allowed),
        "corpus_id_overlap": sorted(
            {c["chunk_id"] for c in chunks} & {c["chunk_id"] for c in old_chunks}
        ),
        "limits": (
            "Only allowed Stage4.1 Train/Validation question texts; no old held-out judgments. "
            "Corpus exact normalized and prefix/suffix120char candidate near duplicates; "
            "not exhaustive semantic/paraphrase/subsequence search. Unresolved pretraining contamination."
        ),
    }


def run():
    check_prior()
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    rawq = pq.read_table(ROOT / "raw/queries.parquet")
    rawc = pq.read_table(ROOT / "raw/corpus.parquet")
    queries = rawq.to_pylist()
    corpus = rawc.to_pylist()
    versions = defaultdict(list)
    for i, c in enumerate(corpus):
        versions[str(c["_id"])].append({"raw_row": i, "text_sha256": text_hash(c["text"])})
    collisions = {k: v for k, v in versions.items() if len(v) > 1}
    # Exact semantics of the pinned official DataLoader._load_corpus dictionary.
    canonical = {str(c["_id"]): c for c in corpus}
    chunks = [{"chunk_id": cid, "text": c["text"]} for cid, c in canonical.items()]
    save(
        ROOT / "manifests/corpus_id_collisions.json",
        {
            "raw_rows": len(corpus),
            "unique_ids": len(canonical),
            "collisions": collisions,
            "resolution": "Pinned official loader dictionary: last row for each ID wins; IDs unchanged",
            "conflicting_text_ids": [
                k for k, v in collisions.items() if len({x["text_sha256"] for x in v}) > 1
            ],
        },
    )
    ids = {c["chunk_id"] for c in chunks}
    if len(ids) != len(chunks) or any(
        not c["chunk_id"] or not isinstance(c["text"], str) for c in chunks
    ):
        raise ValueError("Invalid corpus IDs/text")
    if len({str(q["query_id"]) for q in queries}) != len(queries):
        raise ValueError("Duplicate query IDs")
    inference = [inference_query(q) for q in queries]
    if any(not q["query_text"].strip() for q in inference):
        raise ValueError("Empty question")
    native = []
    binary = []
    nuggets = []
    duplicates = 0
    for q in queries:
        n, b, dup = aggregate_judgments(q, ids)
        native += n
        binary += b
        duplicates += dup
        nuggets.extend(
            {"query_id": str(q["query_id"]), "nugget_id": str(n["_id"]), "text": n["text"]}
            for n in q["nuggets"]
        )
    if len({n["nugget_id"] for n in nuggets}) != len(nuggets):
        raise ValueError("Global nugget ID collision")
    counts = Counter(r["relevance"] for r in native)
    bc = Counter(r["relevance"] for r in binary)
    positive = {r["query_id"] for r in binary if r["relevance"] == 1}
    cohort = [q["query_id"] for q in inference if q["query_id"] in positive]
    jsonl(ROOT / "data/chunks.jsonl", chunks)
    jsonl(ROOT / "data/inference_queries.jsonl", inference)
    jsonl(ROOT / "data/native_nugget_qrels.jsonl", native)
    jsonl(ROOT / "data/binary_query_qrels.jsonl", binary)
    jsonl(ROOT / "data/nuggets.jsonl", nuggets)
    save(
        ROOT / "data/cohort.json",
        {
            "positive_idcg_query_ids": cohort,
            "excluded_zero_idcg_ids": [
                q["query_id"] for q in inference if q["query_id"] not in positive
            ],
            "retrieval_all_queries": len(queries),
            "rule": plan["zero_idcg"],
        },
    )
    positives = Counter(r["query_id"] for r in binary if r["relevance"] == 1)
    nugget_counts = Counter(n["query_id"] for n in nuggets)
    audit = {
        "queries": len(queries),
        "chunks": len(chunks),
        "corpus_raw_rows": len(corpus),
        "corpus_duplicate_id_count": len(collisions),
        "corpus_duplicate_extra_rows": len(corpus) - len(chunks),
        "nuggets": len(nuggets),
        "native_judgments": len(native),
        "native_positive": counts[1],
        "native_negative": counts[0],
        "same_label_duplicate_entries": duplicates,
        "binary_positive": bc[1],
        "binary_explicit_negative": bc[0],
        "binary_partial_unknown": bc[None],
        "binary_fully_unjudged_pairs": len(queries) * len(chunks) - len(binary),
        "positive_idcg_queries": len(cohort),
        "query_positive_counts": dict(positives),
        "nuggets_per_query": dict(nugget_counts),
        "empty_corpus_texts": sum(not c["text"].strip() for c in chunks),
        "query_schema": str(rawq.schema),
        "corpus_schema": str(rawc.schema),
        "published_split": "test repurposed as development pilot",
        "annotations": "Published largely automatic GPT-4o; not human expert gold",
        "corpus_rechunked": False,
    }
    save(ROOT / "manifests/data_audit.json", audit)
    save(ROOT / "manifests/dataset_overlap.json", overlap(inference, chunks))
    files = [*list((ROOT / "raw").glob("*")), *list((ROOT / "data").glob("*"))]
    save(
        ROOT / "dataset_manifest.json",
        {
            "downloaded_at": timestamp(),
            "license": "CC-BY-SA-4.0",
            "revisions": plan["dataset_revisions"],
            "raw_parquet_bytes": sum(p.stat().st_size for p in (ROOT / "raw").glob("*.parquet")),
            "files_sha256": {str(p.relative_to(ROOT)): file_hash(p) for p in files},
            "domain": "langchain",
            "official_query_join": 'query_title + " " + query_text',
            "sources": [
                "https://huggingface.co/datasets/freshstack/queries-oct-2024",
                "https://huggingface.co/datasets/freshstack/corpus-oct-2024",
                "https://fresh-stack.github.io/",
                "https://arxiv.org/abs/2504.13128",
            ],
            "audit": {
                k: v
                for k, v in audit.items()
                if not k.endswith("schema")
                and k not in ["query_positive_counts", "nuggets_per_query"]
            },
        },
    )
    print(
        json.dumps(
            {
                k: v
                for k, v in audit.items()
                if not k.endswith("schema")
                and k not in ["query_positive_counts", "nuggets_per_query"]
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run()
