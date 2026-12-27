import json
from pathlib import Path

import pytest

from adaptive_rag.data.io import write_jsonl


def test_streamlit_save_restart_navigation_and_reviewer_isolation(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    items = tmp_path / "items.jsonl"
    write_jsonl(
        items,
        [
            {
                "item_id": f"i{i}",
                "query_id": f"q{i}",
                "chunk_id": "c",
                "query_text": f"Question {i}",
                "chunk_text": "Use --enable.",
                "section_path": ["Section"],
                "document_revision": "fixed",
                "preceding_context": "before",
                "following_context": "after",
            }
            for i in range(2)
        ],
    )
    monkeypatch.setenv("ANNOTATION_ITEMS", str(items))
    monkeypatch.setenv("ANNOTATION_JUDGMENTS", str(tmp_path / "judgments"))
    app = str(Path("src/adaptive_rag/annotation/app.py").resolve())
    at = AppTest.from_file(app).run()
    assert not at.exception
    at.sidebar.text_input[0].input("alice").run()
    assert not at.exception
    assert at.radio[0].value is None
    at.radio[0].set_value(3)
    at.text_area[0].input("--enable")
    at.text_area[1].input("Direct flag")
    next(b for b in at.button if b.label == "Сохранить").click().run()
    assert not at.exception
    assert at.sidebar.metric[0].value == "1 / 2"
    at.sidebar.button[1].click().run()  # next
    assert not at.exception
    assert at.sidebar.number_input[0].value == 2
    at.sidebar.button[0].click().run()
    assert at.radio[0].value == 3
    restart = AppTest.from_file(app).run()
    restart.sidebar.text_input[0].input("alice").run()
    assert restart.sidebar.number_input[0].value == 2  # first unjudged after restart
    assert restart.sidebar.metric[0].value == "1 / 2"
    restart.sidebar.text_input[0].input("bob").run()
    assert restart.sidebar.metric[0].value == "0 / 2"
    assert restart.radio[0].value is None
    # No automatic sources are loaded into the independent UI.
    assert not (tmp_path / "judgments/llm").exists()
    from adaptive_rag.annotation.store import Store
    from adaptive_rag.data.io import file_hash

    exported = Store(tmp_path / "judgments", "human", file_hash(items)).export("alice")
    assert json.loads(exported)["evidence"] == "--enable"
