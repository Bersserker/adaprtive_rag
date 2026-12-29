"""Separate diagnostic executions; no instrumentation in primary E2E observations."""

import time
from contextlib import ExitStack
from unittest.mock import patch

from adaptive_rag.data.io import read_jsonl
from adaptive_rag.retrieval import core
from adaptive_rag.routing.efficiency44 import ROOT, STRATEGIES, append


class TokenizerTimer:
    def __init__(self, original, spans, label):
        self.original, self.spans, self.label = original, spans, label

    def __call__(self, *args, **kwargs):
        start = time.perf_counter_ns()
        result = self.original(*args, **kwargs)
        self.spans.append((self.label, (time.perf_counter_ns() - start) / 1e6))
        return result

    def __getattr__(self, name):
        return getattr(self.original, name)


def diagnostic(suite, rt, manifest, qs):
    path = ROOT / "component_observations.jsonl"
    old = read_jsonl(path) if path.exists() else []
    done = {(r["query_id"], r["strategy_id"]) for r in old}
    for qid in manifest["diagnostic"]:
        for strategy in STRATEGIES:
            if (qid, strategy) in done:
                continue
            spans, events = [], []

            def timed(original, label, spans=spans):
                def call(*args, **kwargs):
                    start = time.perf_counter_ns()
                    result = original(*args, **kwargs)
                    spans.append((label, (time.perf_counter_ns() - start) / 1e6))
                    return result

                return call

            def gpu_timed(original, label, events=events):
                def call(*args, **kwargs):
                    start, end = (
                        rt.torch.cuda.Event(enable_timing=True),
                        rt.torch.cuda.Event(enable_timing=True),
                    )
                    start.record()
                    result = original(*args, **kwargs)
                    end.record()
                    events.append((label, start, end))
                    return result

                return call

            with ExitStack() as stack:
                for obj, method, label in (
                    (suite.bm25, "search", "bm25_search_inclusive"),
                    (suite.dense, "search", "dense_search_inclusive"),
                    (suite.dense.encoder, "encode", "query_embedding_inclusive"),
                    (suite.reranker, "score", "reranker_inclusive"),
                    (core, "reciprocal_rank_fusion", "rrf_fusion"),
                    (core, "rank", "ranking_preparation_nested"),
                    (core, "tokenize", "lexical_tokenization_nested"),
                ):
                    stack.enter_context(
                        patch.object(obj, method, timed(getattr(obj, method), label))
                    )
                for obj, label in (
                    (suite.dense.encoder, "embedding"),
                    (suite.reranker, "reranker"),
                ):
                    stack.enter_context(
                        patch.object(
                            obj,
                            "tokenizer",
                            TokenizerTimer(obj.tokenizer, spans, label + "_tokenization"),
                        )
                    )
                    stack.enter_context(
                        patch.object(
                            obj.model,
                            "forward",
                            gpu_timed(obj.model.forward, label + "_gpu_forward"),
                        )
                    )
                rt.synchronize()
                started = time.perf_counter_ns()
                hits, trace = suite.search(qs[qid]["query_text"], strategy, 10)
                final = [h.chunk_id for h in hits[:5]]
                rt.synchronize()
                total = (time.perf_counter_ns() - started) / 1e6
            sums = {}
            counts = {}
            for label, duration in spans:
                sums[label] = sums.get(label, 0) + duration
                counts[label] = counts.get(label, 0) + 1
            for label, start, end in events:
                sums[label] = sums.get(label, 0) + start.elapsed_time(end)
                counts[label] = counts.get(label, 0) + 1
            append(
                path,
                {
                    "query_id": qid,
                    "strategy_id": strategy,
                    "measurement": "separate_instrumented_diagnostic",
                    "total_ms": total,
                    "spans_ms": sums,
                    "span_counts": counts,
                    "trace": trace,
                    "final_context_chunk_ids": final,
                    "ranked_ids": [h.chunk_id for h in hits],
                },
            )
