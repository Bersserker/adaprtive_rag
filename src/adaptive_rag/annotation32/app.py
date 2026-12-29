"""Stage-3.2 manual workstation using the existing human Store and evidence validator."""

import os
from pathlib import Path

import streamlit as st

from adaptive_rag.annotation.store import Store
from adaptive_rag.annotation32.common import (
    GUIDELINES,
    PACKAGE,
    WORK,
    initialize,
    load_items,
    progress,
)
from adaptive_rag.annotation32.rationale_templates import TEMPLATES, VERSION, choices, label
from adaptive_rag.annotation32.workflow import audit_available
from adaptive_rag.data.io import file_hash

st.set_page_config(page_title="Калибровка разметки", layout="wide")
st.title("Независимая ручная разметка — этап 3.2")
package = Path(os.environ.get("ANNOTATION_PACKAGE", str(PACKAGE)))
work = Path(os.environ.get("ANNOTATION_WORK", str(WORK)))
initialize(package, work)
subsets = ["calibration"] + (["audit"] if audit_available(work) else [])
subset = st.sidebar.selectbox("Выборка", subsets)
st.sidebar.caption(
    "Audit закрыт до завершения калибровки и фиксации методики. Production недоступен."
)
path, items = load_items(subset, package)
reviewer = st.sidebar.text_input("reviewer_id", max_chars=64)
if not reviewer:
    st.info("Введите постоянный reviewer_id. Вопросы и документация показаны в оригинале.")
    st.stop()
store = Store(work / "judgments", "human", file_hash(path))
saved = store.latest(reviewer)
p = progress(items, saved)
st.sidebar.metric("Обработано пар", f"{p['pairs_done']} / {p['pairs_total']}")
st.sidebar.metric("Полностью размечено запросов", f"{p['queries_done']} / {p['queries_total']}")
st.sidebar.progress(p["pairs_done"] / p["pairs_total"])
hide_done = st.sidebar.checkbox("Только неразмеченные пары", value=True)
visible = [r for r in items if not hide_done or r["item_id"] not in saved]
st.sidebar.download_button(
    "Экспорт моих оценок JSONL",
    store.export(reviewer).encode("utf-8"),
    file_name=f"human-{subset}-{reviewer}.jsonl",
    mime="application/x-ndjson",
)
with st.expander("Прогресс по запросам"):
    st.dataframe(
        [
            {"query_id": q, "размечено пар": g["done"], "всего пар": g["total"]}
            for q, g in p["by_query"].items()
        ],
        hide_index=True,
    )
if not visible:
    st.success("Все пары этой выборки сохранены. Экспортируйте свои оценки.")
    st.stop()
ids = [r["item_id"] for r in visible]
if st.session_state.get("selected_item") not in ids:
    st.session_state.selected_item = ids[0]
selected = st.sidebar.selectbox("Запись", ids, key="selected_item")
i = ids.index(selected)
prev, nxt = st.sidebar.columns(2)


def move(offset):
    st.session_state.selected_item = ids[i + offset]


prev.button("Назад", disabled=i == 0, on_click=move, args=(-1,))
nxt.button("Вперёд", disabled=i == len(ids) - 1, on_click=move, args=(1,))
item = next(r for r in visible if r["item_id"] == selected)
old = saved.get(selected, {})
st.caption(f"{selected} · осталось {len(visible)} пар в текущем фильтре")
st.subheader("Вопрос")
st.text(item["query_text"])
st.caption("Раздел: " + " / ".join(item["section_path"]))
st.caption("Ревизия: " + item["document_revision"])
st.subheader("Оцениваемый фрагмент")
st.text(item["chunk_text"])
with st.expander("Соседний контекст — не источник evidence"):
    st.text(item["preceding_context"])
    st.text(item["following_context"])
st.caption(
    "0 — нерелевантный; 1 — тематически связан; "
    "2 — существенная часть; 3 — прямой достаточный ответ."
)
edit = st.checkbox("Я намеренно исправляю свою сохранённую оценку", value=False) if old else True
# Per-item widget keys retain drafts across template/grade reruns without leaking
# a previous item's rationale into the next task.
base = f"{reviewer}-{subset}-{selected}-{old.get('revision', 0)}"
rationale_key = base + "-rationale"


def apply_template(template_key, target_key):
    code = st.session_state[template_key]
    if code is not None:
        st.session_state[target_key] = TEMPLATES[code][2]


def grade_changed(target_key, item_key):
    # Clear a now-inapplicable untouched template, preserving custom draft text.
    if st.session_state.get(target_key) in {row[2] for row in TEMPLATES.values()}:
        st.session_state[target_key] = ""
    for value in (None, 0, 1, 2, 3):
        key = item_key + f"-template-{value}"
        if key in st.session_state:
            st.session_state[key] = None


grade = st.radio(
    "Релевантность",
    [0, 1, 2, 3],
    index=old.get("relevance"),
    horizontal=True,
    key=base + "-grade",
    on_change=grade_changed,
    args=(rationale_key, base),
)
options = choices(grade)
previous_template = old.get("rationale_template_code")
template_key = base + f"-template-{grade}"
template = st.selectbox(
    "Шаблон обоснования",
    options,
    format_func=label,
    index=options.index(previous_template) if previous_template in options else 0,
    key=template_key,
    on_change=apply_template,
    args=(template_key, rationale_key),
    disabled=grade is None or not edit,
)
st.caption(
    "Сначала выберите оценку, затем подходящий шаблон. Текст можно изменить или "
    "дополнить конкретикой. Выбор шаблона не сохраняет оценку."
)
evidence = st.text_area(
    "Evidence: точная цитата из целевого фрагмента",
    value=old.get("evidence", ""),
    key=base + "-evidence",
)
rationale = st.text_area(
    "Обоснование / комментарий",
    value=old.get("rationale", ""),
    key=rationale_key,
)
disputed = st.checkbox("Спорный случай", value=old.get("disputed", False), key=base + "-disputed")
submit = st.button("Сохранить и перейти к следующей", disabled=not edit, key=base + "-save")

if submit:
    try:
        store.save(
            reviewer,
            item,
            {
                "relevance": grade,
                "evidence": evidence,
                "rationale": rationale,
                "disputed": disputed,
                "workflow_version": "3.2-v1",
                "ui_version": "human-templates-v1",
                "rationale_template_code": template,
                "rationale_template_version": VERSION if template else None,
                "rationale_template_edited": rationale != TEMPLATES[template][2]
                if template
                else None,
                "guidelines_sha256": file_hash(GUIDELINES),
            },
            old.get("revision", 0),
        )
    except ValueError as exc:
        st.error(str(exc))
    else:
        st.rerun()
st.caption("Сохраняйте перед переходом. Автоматические и чужие оценки не загружаются.")
