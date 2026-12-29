import json

from streamlit.testing.v1 import AppTest

from adaptive_rag.annotation32.common import load_items
from adaptive_rag.annotation32.rationale_templates import TEMPLATES, choices


def test_template_ui_save_resume_and_draft_isolation(tmp_path, monkeypatch):
    monkeypatch.setenv("ANNOTATION_WORK", str(tmp_path))
    app = AppTest.from_file("src/adaptive_rag/annotation32/app.py", default_timeout=20).run()
    app.text_input[0].set_value("synthetic_reviewer").run()
    assert not app.exception
    app.radio[0].set_value(2).run()
    select = next(w for w in app.selectbox if w.label == "Шаблон обоснования")
    assert select.options == ["Своё обоснование"] + [
        f"{c} — {TEMPLATES[c][1]}" for c in choices(2)[1:]
    ]
    select.set_value("R2.4").run()
    assert app.text_area[1].value == TEMPLATES["R2.4"][2]
    assert app.radio[0].value == 2
    item = load_items()[1][0]
    app.text_area[0].set_value(item["chunk_text"][:30]).run()
    app.text_area[1].set_value(TEMPLATES["R2.4"][2] + " Дополнение.").run()
    next(w for w in app.button if w.label == "Сохранить и перейти к следующей").click().run()
    assert not app.exception and not app.error
    assert app.text_area[1].value == ""  # no rationale inherited by next task
    from adaptive_rag.annotation.store import Store
    from adaptive_rag.data.io import file_hash

    store = Store(tmp_path / "judgments", "human", file_hash(load_items()[0]))
    saved = store.latest("synthetic_reviewer")
    row = saved[item["item_id"]]
    assert row["rationale_template_code"] == "R2.4"
    assert row["rationale_template_edited"] is True
    assert row["relevance"] == 2 and row["evidence"] == item["chunk_text"][:30]
    assert json.loads(store.export("synthetic_reviewer"))["rationale"] == row["rationale"]
    restarted = AppTest.from_file("src/adaptive_rag/annotation32/app.py").run()
    restarted.text_input[0].set_value("synthetic_reviewer").run()
    assert restarted.sidebar.metric[0].value == "1 / 252"


def test_grade_change_clears_untouched_template_but_preserves_custom(tmp_path, monkeypatch):
    monkeypatch.setenv("ANNOTATION_WORK", str(tmp_path))
    app = AppTest.from_file("src/adaptive_rag/annotation32/app.py").run()
    app.text_input[0].set_value("synthetic_reviewer").run()
    assert app.radio[0].value is None and app.text_area[1].value == ""
    app.radio[0].set_value(0).run()
    next(w for w in app.selectbox if w.label == "Шаблон обоснования").set_value("R0.1").run()
    app.radio[0].set_value(3).run()
    assert app.text_area[1].value == ""
    app.text_area[1].set_value("Собственное объяснение").run()
    app.radio[0].set_value(1).run()
    assert app.text_area[1].value == "Собственное объяснение"
    assert not app.exception

    app.radio[0].set_value(0).run()
    template = next(w for w in app.selectbox if w.label == "Шаблон обоснования")
    assert template.value is None
    assert app.text_area[1].value == "Собственное объяснение"
