import json
import sqlite3

import pytest

from adaptive_rag.annotation.store import item_hash
from adaptive_rag.annotation32.calibration_evaluation import freeze_human, paired_delta, score
from adaptive_rag.annotation32.common import load_items
from adaptive_rag.data.io import file_hash, read_jsonl


def test_selective_coverage_and_paired_improvement():
    items = {str(i): {"query_id": str(i // 2)} for i in range(6)}
    types = {k: "type" for k in items}
    human = {str(i): {"relevance": grade} for i, grade in enumerate([0, 1, 2, 3, 0, 3])}
    left = {k: {"relevance": 0} for k in items}
    right = {k: dict(v) for k, v in human.items()}
    result = score(["0", "2"], human, right, items, types, iterations=10)
    assert result["paired"] == 2 and result["coverage_of_252"] == pytest.approx(1 / 3)
    assert result["overall"]["accuracy"] == 1
    assert len(result["missing_not_scored_as_any_grade"]) == 4
    assert result["overall"]["macro_f1"] == 0.5  # fixed four labels, absent classes zero
    delta = paired_delta(items.keys(), human, left, right, items, iterations=100)
    assert delta["right_minus_left"]["accuracy"] == pytest.approx(2 / 3)
    assert delta["right_minus_left"]["binary_accuracy"] == 0.5
    assert delta["bootstrap_95"]["accuracy"]["valid_replicates"] == 100
    assert delta == paired_delta(items.keys(), human, left, right, items, iterations=100)


def test_human_freeze_exact_latest_only_and_no_source_changes(tmp_path):
    path, items = load_items("calibration")
    db = tmp_path / "human.sqlite3"
    values = []
    for item in items:
        row = {
            **item,
            "reviewer_id": "synthetic",
            "judgment_source": "human",
            "item_sha256": item_hash(item),
            "relevance": 0,
            "evidence": item["chunk_text"][:20],
            "rationale": "Synthetic fixture",
            "disputed": False,
            "revision": 1,
        }
        values.append((file_hash(path), "synthetic", item["item_id"], 1, json.dumps(row)))
    changed = json.loads(values[0][-1])
    changed.update(relevance=1, revision=2)
    values.append((file_hash(path), "synthetic", items[0]["item_id"], 2, json.dumps(changed)))
    values.append((file_hash(path), "other", items[0]["item_id"], 1, values[0][-1]))
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE judgments(dataset,reviewer,item,revision,payload)")
        connection.executemany("INSERT INTO judgments VALUES(?,?,?,?,?)", values)
    before = file_hash(db)
    _, human = freeze_human(tmp_path / "out", "synthetic", db)
    exported = read_jsonl(tmp_path / "out/human/calibration-synthetic.jsonl")
    assert len(exported) == 252 and human[items[0]["item_id"]]["revision"] == 2
    assert all(r["reviewer_id"] == "synthetic" for r in exported)
    assert file_hash(db) == before
    with pytest.raises(ValueError, match="252-pair"):
        freeze_human(tmp_path / "incomplete", "other", db)
