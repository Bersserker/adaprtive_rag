"""Run with streamlit run; reads only blind items and the reviewer's human records."""

import os
from pathlib import Path

import streamlit as st

from adaptive_rag.annotation.store import Store
from adaptive_rag.data.io import file_hash, read_jsonl

st.set_page_config(page_title="Независимая разметка", layout="wide")
st.title("Независимая градуированная разметка")
items_path = Path(
    os.environ.get("ANNOTATION_ITEMS", "artifacts/annotation/stage31/reviewer/items.jsonl")
)
root = Path(os.environ.get("ANNOTATION_JUDGMENTS", "artifacts/annotation/stage31/judgments"))
if not items_path.is_file():
    st.error("Набор не найден. Сначала выполните подготовку этапа 3.1.")
    st.stop()
items = read_jsonl(items_path)
if not items:
    st.info("В этой выборке пока нет записей.")
    st.stop()
reviewer = st.sidebar.text_input("reviewer_id", value="", max_chars=64)
if not reviewer:
    st.info("Введите reviewer_id, чтобы начать или продолжить разметку.")
    st.stop()
store = Store(root, "human", file_hash(items_path))
saved = store.latest(reviewer)
scope = f"{items_path}:{reviewer}"
if st.session_state.get("scope") != scope:
    st.session_state.scope = scope
    st.session_state.position = next(
        (i + 1 for i, r in enumerate(items) if r["item_id"] not in saved), 1
    )
st.sidebar.metric("Обработано", f"{len(saved)} / {len(items)}")
st.sidebar.progress(len(saved) / len(items))
st.sidebar.caption("Сохраняйте форму перед переходом. Несохранённые изменения теряются.")
position = st.sidebar.number_input(
    "Запись", min_value=1, max_value=len(items), step=1, key="position"
)


def move(delta):
    st.session_state.position += delta


def next_unjudged():
    st.session_state.position = next(
        (i + 1 for i, r in enumerate(items) if r["item_id"] not in saved), position
    )


previous, following = st.sidebar.columns(2)
previous.button("Назад", disabled=position == 1, on_click=move, args=(-1,))
following.button("Вперёд", disabled=position == len(items), on_click=move, args=(1,))
st.sidebar.button("Следующая без оценки", on_click=next_unjudged)
st.sidebar.download_button(
    "Экспорт JSONL",
    store.export(reviewer),
    file_name=f"human-{reviewer}.jsonl",
    mime="application/x-ndjson",
)
item = items[position - 1]
old = saved.get(item["item_id"], {})
st.caption(f"{position} / {len(items)} · {item['item_id']}")
st.subheader("Вопрос")
st.text(item["query_text"])
st.caption("Раздел: " + " / ".join(item["section_path"]))
st.caption("Ревизия документа: " + item["document_revision"])
st.subheader("Оцениваемый фрагмент")
st.text(item["chunk_text"])
with st.expander("Соседний контекст — только для понимания раздела"):
    st.text(item["preceding_context"])
    st.text(item["following_context"])
st.caption(
    "0 — нерелевантный; 1 — тематически связан; 2 — часть ответа; 3 — прямой достаточный ответ."
)
st.caption(
    "Для 0 тоже укажите цитату, показывающую фактическую тему, и объясните отсутствие ответа."
)
with st.form(f"judgment-{scope}-{item['item_id']}-{old.get('revision', 0)}"):
    relevance = st.radio("Relevance", [0, 1, 2, 3], index=old.get("relevance"), horizontal=True)
    evidence = st.text_area(
        "Evidence: вставьте точную цитату из оцениваемого фрагмента", value=old.get("evidence", "")
    )
    rationale = st.text_area("Обоснование / комментарий", value=old.get("rationale", ""))
    disputed = st.checkbox("Спорный случай", value=old.get("disputed", False))
    submitted = st.form_submit_button("Сохранить")
if submitted:
    try:
        store.save(
            reviewer,
            item,
            {
                "relevance": relevance,
                "evidence": evidence,
                "rationale": rationale,
                "disputed": disputed,
            },
            expected_revision=old.get("revision", 0),
        )
    except ValueError as exc:
        st.error(str(exc))
    else:
        st.rerun()
