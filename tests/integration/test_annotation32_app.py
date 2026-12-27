from pathlib import Path

import pytest


def test_manual_calibration_progress_resume_skip_and_no_llm(tmp_path, monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    # Use immutable real calibration texts, write only synthetic technical judgments to pytest tmp.
    source = Path("artifacts/annotation/stage31")
    if not source.exists():
        pytest.skip("Local approved annotation package absent")
    monkeypatch.setenv("ANNOTATION_PACKAGE", str(source))
    monkeypatch.setenv("ANNOTATION_WORK", str(tmp_path / "work"))
    app = str(Path("src/adaptive_rag/annotation32/app.py").resolve())
    a = AppTest.from_file(app).run()
    assert a.sidebar.selectbox[0].options == ["calibration"]
    a.sidebar.text_input[0].input("technical_test").run()
    assert a.sidebar.metric[0].value == "0 / 252"
    assert a.sidebar.metric[1].value == "0 / 25"
    original_id = a.sidebar.selectbox[1].value
    # Copy an exact displayed text fragment; this is a fixture smoke, never a scientific judgment.
    from adaptive_rag.annotation32.common import load_items

    _, items = load_items("calibration")
    target = next(r for r in items if r["item_id"] == original_id)
    a.radio[0].set_value(0)
    a.text_area[0].input(target["chunk_text"][:30])
    a.text_area[1].input("Synthetic UI check only")
    next(b for b in a.button if b.label == "Сохранить и перейти к следующей").click().run()
    assert not a.exception
    assert a.sidebar.metric[0].value == "1 / 252"
    assert original_id not in a.sidebar.selectbox[1].options
    next(b for b in a.sidebar.button if b.label == "Вперёд").click().run()
    assert not a.exception
    restart = AppTest.from_file(app).run()
    restart.sidebar.text_input[0].input("technical_test").run()
    assert restart.sidebar.metric[0].value == "1 / 252"
    assert original_id not in restart.sidebar.selectbox[1].options
    restart.sidebar.text_input[0].input("other_reviewer").run()
    assert restart.sidebar.metric[0].value == "0 / 252"
    assert not (tmp_path / "work/llm_calibration").exists()
