import json
import datetime
import streamlit as st

from tutor.lessons import COURSES
from tutor.llm import ask_tutor

st.set_page_config(page_title="Репетитор-ИИ", page_icon="📚", layout="centered")
st.title("📚 Репетитор-ИИ — первый класс")
st.caption("Уроки, контрольные и подсказки Алены. Все работы сохраняются для родителей.")

# ── Выбор предмета и урока ─────────────────────────────────────────
course = st.sidebar.selectbox("Предмет", list(COURSES))
lesson = st.sidebar.radio(
    "Урок",
    [l["title"] for l in COURSES[course]],
    format_func=lambda t: f"  {t}",
)
current = f"{course}/{lesson}"

# Сброс ответов при смене урока
if st.session_state.get("current") != current:
    st.session_state.current = current
    st.session_state.answers = {}
    st.session_state.checked = False

st.header(lesson)
st.divider()

# ── Задания урока ─────────────────────────────────────────────────
tasks = next(l for l in COURSES[course] if l["title"] == lesson)["tasks"]

for i, task in enumerate(tasks):
    with st.container(border=True):
        st.markdown(f"**Задание {i + 1} из {len(tasks)}**")
        st.write(task["question"])

        if task["type"] == "choice":
            ans = st.radio("Выбери ответ:", task["options"], key=f"ans{i}", index=None)
        else:
            ans = st.text_input("Напиши свой ответ:", key=f"ans{i}")
        st.session_state.answers[i] = ans

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🤔 Подсказка Алены", key=f"hint{i}"):
                question = (
                    f"Урок: {lesson}. Задание: {task['question']}. "
                    f"Ученик ответил: {ans or 'ещё не ответил'}. "
                    "Объясни первокласснику, как решать, простыми словами, "
                    "не называя правильный ответ. Максимум 3 предложения."
                )
                try:
                    st.info(ask_tutor("", [{"role": "user", "content": question}]))
                except Exception:
                    st.info("Алена сейчас не может ответить. Попробуй ещё раз через минутку.")
        with col2:
            if task.get("hint") and st.session_state.checked:
                st.caption(f"💡 {task['hint']}")

# ── Проверка контрольной ──────────────────────────────────────────
if st.button("✅ Проверить работу", type="primary", use_container_width=True):
    st.session_state.checked = True
    correct = 0
    for i, task in enumerate(tasks):
        given = (st.session_state.answers.get(i) or "").strip().lower()
        if given == str(task["answer"]).strip().lower():
            correct += 1
            st.success(f"Задание {i + 1}: верно! ⭐")
        else:
            st.error(f"Задание {i + 1}: неверно. Правильный ответ: {task['answer']}")

    total = len(tasks)
    stars = "⭐" * max(1, correct * 5 // total)
    st.markdown(f"### Результат: {correct} из {total} {stars}")

    # Журнал для родителей
    with open("progress.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(
            {
                "дата": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
                "предмет": course,
                "урок": lesson,
                "верно": correct,
                "всего": total,
            },
            ensure_ascii=False,
        ) + "\n")

# ── Журнал для родителей ─────────────────────────────────────────
with st.sidebar.expander("📋 Журнал для родителей"):
    try:
        lines = open("progress.jsonl", encoding="utf-8").readlines()
        for line in reversed(lines[-10:]):
            rec = json.loads(line)
            st.write(f"{rec['дата']} — {rec['предмет']}, «{rec['урок']}»: {rec['верно']}/{rec['всего']}")
    except FileNotFoundError:
        st.write("Пока пусто — пройдите первый урок!")
