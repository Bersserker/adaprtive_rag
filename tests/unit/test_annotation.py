import json
from pathlib import Path

import pytest

from adaptive_rag.annotation.analysis import analyze
from adaptive_rag.annotation.quality import agreement, compare
from adaptive_rag.annotation.store import Store, item_hash, validate_judgment
from adaptive_rag.data.io import file_hash, write_json, write_jsonl
from adaptive_rag.data.pooling import STRATEGIES


@pytest.fixture
def item():
    return {
        "item_id": "i1",
        "query_id": "q1",
        "chunk_id": "c1",
        "query_text": "How to enable?",
        "chunk_text": "Use --enable to enable X.",
        "section_path": ["X"],
        "document_revision": "fixed",
        "preceding_context": "",
        "following_context": "",
    }


def judgment(grade=3):
    return {
        "relevance": grade,
        "evidence": "--enable",
        "rationale": "Names the flag.",
        "disputed": False,
    }


def test_store_resume_revision_reviewer_isolation_and_evidence(tmp_path, item):
    store = Store(tmp_path, "human", "dataset-hash")
    first = store.save("alice", item, judgment())
    assert first["evidence_char_start"] == 4
    assert first["evidence_char_end"] == 12
    assert Store(tmp_path, "human", "dataset-hash").latest("alice")["i1"] == first
    assert store.latest("bob") == {}
    assert Store(tmp_path, "llm", "dataset-hash").latest("alice") == {}
    assert Store(tmp_path, "human", "other-dataset").latest("alice") == {}
    with pytest.raises(ValueError, match="Stale"):
        store.save("alice", item, judgment(2))
    second = store.save("alice", item, judgment(2), expected_revision=1)
    assert second["revision"] == 2
    assert json.loads(store.export("alice"))["relevance"] == 2
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM judgments").fetchone()[0] == 2
    with pytest.raises(ValueError):
        store.save("../bad", item, judgment())


@pytest.mark.parametrize(
    "patch",
    [
        {"relevance": True},
        {"relevance": 4},
        {"evidence": ""},
        {"evidence": "outside chunk"},
        {"rationale": " "},
        {"disputed": "false"},
    ],
)
def test_invalid_judgments(item, patch):
    with pytest.raises(ValueError):
        validate_judgment(item, {**judgment(), **patch})


def test_agreement_hand_computed():
    result = agreement([0, 0, 1, 1], [0, 1, 0, 1])
    assert result["accuracy"] == 0.5
    assert result["macro_f1"] == 0.25  # two present classes F1=.5, two absent classes=0
    assert result["quadratic_weighted_kappa"] == pytest.approx(0)
    assert result["confusion_matrix"] == [[1, 1, 0, 0], [1, 1, 0, 0], [0] * 4, [0] * 4]
    assert agreement([0, 1, 2, 3], [0, 1, 2, 3])["quadratic_weighted_kappa"] == 1
    assert agreement([0, 0], [0, 0])["quadratic_weighted_kappa"] is None
    assert agreement([], [])["accuracy"] is None
    with pytest.raises(ValueError):
        agreement([0], [])


def test_compare_missing_disagreements_and_type_breakdown(tmp_path, item):
    store = Store(tmp_path, "human", "d")
    a = store.save("alice", item, judgment())
    b = store.save("bob", item, judgment(2))
    mapping = [{"item_id": "i1", "query_type": "procedure", "subset": "audit"}]
    result, disputes = compare([a], [b], mapping)
    assert result["overall"]["n"] == 1
    assert result["by_query_type"]["procedure"]["accuracy"] == 0
    assert disputes[0]["left"]["relevance"] == 3
    assert result["by_subset"]["audit"]["n"] == 1
    assert compare([a], [], mapping)[0]["left_only"] == ["i1"]
    with pytest.raises(ValueError, match="independent"):
        compare([a], [a], mapping)
    with pytest.raises(ValueError, match="Duplicate"):
        compare([a, a], [b], mapping)
    with pytest.raises(ValueError, match="Different target"):
        compare([a], [{**b, "item_sha256": "bad"}], mapping)


def test_ties_zero_regret_pairwise_and_hindsight_cost():
    matrix, timings = [], []
    values = [[0, 0, 0, 0], [1, 1, 0.5, 0.5], [0, 0, 0, 1]]
    for i, scores in enumerate(values):
        for s, score in zip(STRATEGIES, scores, strict=True):
            matrix.append(
                {
                    "query_id": str(i),
                    "strategy_id": s,
                    "query_type": "type-a" if i < 2 else "type-b",
                    "ndcg_at_5": score,
                }
            )
            for rep in range(2):
                timings.append(
                    {
                        "query_id": str(i),
                        "strategy_id": s,
                        "repetition": rep,
                        "measurement": "online_pipeline",
                        "milliseconds": 10 if s == "dense" else 100,
                    }
                )
    result, rows = analyze(matrix, timings)
    assert result["unique_wins"] == dict(bm25=0, dense=0, hybrid_rrf=0, hybrid_rerank=1)
    assert result["all_optimal_ties_inclusive_wins"]["bm25"] == 2
    assert result["strict_wins_over_baseline"]["dense"] == 1
    assert result["tie_size_distribution"] == {4: 1, 2: 1, 1: 1}
    assert result["all_zero"] == 1
    assert result["pairwise_win_loss_tie"]["bm25"]["hybrid_rerank"] == dict(win=1, loss=1, tie=1)
    assert result["regret_distribution"]["hybrid_rerank"]["mean"] == pytest.approx(1 / 6)
    assert sum(
        g["overall_gap_contribution"] for g in result["by_query_type"].values()
    ) == pytest.approx(1 / 6)
    assert result["theoretical_compute"]["avoided_rerank_calls"] == 2
    assert result["hindsight_timing_replay"]["selected_saved_ms_sum"] == 120
    assert rows[0]["all_zero"]
    with pytest.raises(ValueError):
        analyze(matrix[:-1], timings)
    with pytest.raises(ValueError):
        analyze(matrix, timings[:-1])


def test_local_api_retry_validation_resume_and_model_identity(tmp_path, item):
    pytest.importorskip("jsonschema")
    from adaptive_rag.annotation.llm import annotate

    path, config = tmp_path / "items.jsonl", tmp_path / "config.json"
    write_jsonl(path, [item])
    write_json(
        config,
        {
            "endpoint": "http://127.0.0.1:8000/v1",
            "model_name": "local",
            "model_revision": "sha256-fixed",
            "temperature": 0,
            "attempts": 3,
        },
    )
    requests = []

    def transport(url, payload, timeout):
        requests.append(payload)
        content = {**judgment(), "evidence": "invented"} if len(requests) == 1 else judgment()
        return {
            "model": "local",
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content)}}],
        }

    root = tmp_path / "judgments"
    assert (
        annotate(path, root, config, 1, transport=transport, sleep=lambda _: None)["total_saved"]
        == 1
    )
    assert len(requests) == 2
    assert requests[0]["response_format"]["json_schema"]["strict"]
    assert annotate(path, root, config, 1, transport=transport)["completed_this_call"] == 0
    assert len(requests) == 2
    saved = Store(root, "llm", file_hash(path)).latest("llm-draft")["i1"]
    assert saved["item_sha256"] == item_hash(item)
    assert saved["prompt_version"] and saved["model_revision"] == "sha256-fixed"
    new = json.loads(config.read_text())
    write_json(config, {**new, "temperature": 0.1})
    with pytest.raises(ValueError, match="identity"):
        annotate(path, root, config)


@pytest.mark.parametrize(
    "url",
    [
        "https://api.openai.com/v1",
        "http://localhost:8000/v1",
        "http://10.0.0.1/v1",
        "http://127.0.0.1.evil/v1",
        "http://127.0.0.1/v1?redirect=x",
        "http://user:pass@127.0.0.1/v1",
        "file:///v1",
    ],
)
def test_no_external_api(url):
    pytest.importorskip("jsonschema")
    from adaptive_rag.annotation.llm import local_endpoint

    with pytest.raises(ValueError):
        local_endpoint(url)


def test_redirect_refusal_and_schema_retry_failure(tmp_path, item):
    pytest.importorskip("jsonschema")
    from adaptive_rag.annotation.llm import NoRedirect, annotate

    with pytest.raises(ValueError, match="redirect"):
        NoRedirect().redirect_request(None, None, 302, "", {}, "http://external/")
    path, config = tmp_path / "items.jsonl", tmp_path / "config.json"
    write_jsonl(path, [item])
    write_json(
        config,
        {
            "endpoint": "http://127.0.0.1:8000/v1",
            "model_name": "local",
            "model_revision": "fixed",
            "temperature": 0,
            "attempts": 2,
        },
    )
    calls = []

    def transport(*args):
        calls.append(1)
        return {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {
                        "content": json.dumps({**judgment(), "unexpected": "schema violation"})
                    },
                }
            ]
        }

    result = annotate(path, tmp_path / "out", config, 1, transport=transport, sleep=lambda _: None)
    assert result["failed_items"] == ["i1"]
    assert result["total_saved"] == 0
    assert len(calls) == 2
    assert "How to enable" not in (tmp_path / "out/llm/events.log").read_text()


def test_prepared_real_pool_disjoint_blind_and_reproducible(tmp_path):
    # Offline local artifacts only; skip in a clean clone without the approved data.
    run = Path("artifacts/runs/stage3/stage3-1798322390567674881-a0862018")
    if not run.exists():
        pytest.skip("Approved local pilot not present")
    from adaptive_rag.annotation.prepare import prepare
    from adaptive_rag.data.io import read_jsonl

    a, b = tmp_path / "a", tmp_path / "b"
    manifest = prepare(run, Path("data/processed/dev_v1"), a)
    second = prepare(run, Path("data/processed/dev_v1"), b)
    assert manifest == second
    rows = read_jsonl(a / "reviewer/items.jsonl")
    mapping = read_jsonl(a / "coordinator/mapping.jsonl")
    assert len(rows) == 2027
    assert all(r["query_text"] and r["chunk_text"] and r["section_path"] for r in rows)
    forbidden = {"strategy_id", "rank", "score", "source_anchor", "relevance", "source_chunk"}
    assert all(not forbidden & r.keys() for r in rows)
    assert all(not r["query_id"].startswith("kubernetes") for r in rows)
    calibration = {m["query_id"] for m in mapping if m["subset"] == "calibration"}
    audit = {m["query_id"] for m in mapping if m["subset"] == "audit"}
    assert len(calibration) == len(audit) == 25
    assert not calibration & audit
    assert manifest["subset_pairs"] == dict(calibration=252, audit=264, production=1511)
    with pytest.raises(ValueError, match="fresh"):
        prepare(run, Path("data/processed/dev_v1"), a)
