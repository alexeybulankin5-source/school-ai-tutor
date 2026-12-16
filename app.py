import json
import datetime
import urllib.parse
import streamlit as st
import streamlit.components.v1 as components

from tutor.lessons import COURSES
from tutor.llm import ask_tutor

st.set_page_config(page_title="Репетитор-ИИ", page_icon="📚", layout="centered")
st.title("📚 Репетитор-ИИ — первый класс")
st.caption("Уроки, контрольные и подсказки Алены. Все работы сохраняются для родителей.")


def показать_видео(url: str):
    if "youtube.com" in url or "youtu.be" in url:
        st.video(url)
    elif "rutube.ru/video/" in url:
        код = url.rstrip("/").split("/")[-1]
        components.iframe(f"https://rutube.ru/play/embed/{код}", width=640, height=360, scrolling=False)
    else:
        st.video(url)


def показать_картинку(task: dict):
    if task.get("photo"):
        ссылка = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
                  + urllib.parse.quote(task["photo"]) + "?width=480")
        st.image(ссылка, width=280)
    elif task.get("emoji"):
        st.markdown(f"<div style='font-size:56px'>{task['emoji']}</div>", unsafe_allow_html=True)


# ── Выбор предмета и урока ─────────────────────────────────────────
course = st.sidebar.selectbox("Предмет", list(COURSES))
уроки = COURSES[course]
lesson = st.sidebar.radio("Урок", [l["title"] for l in уроки])
current = f"{course}/{lesson}"
данные_урока = next(l for l in уроки if l["title"] == lesson)

# Сброс ответов при смене урока
if st.session_state.get("current") != current:
    st.session_state.current = current
    st.session_state.answers = {}
    st.session_state.checked = False

st.header(lesson)

# ── Видеоурок ──────────────────────────────────────────────────────
if данные_урока.get("video"):
    показать_видео(данные_урока["video"]["url"])
    st.caption(f"🎬 {данные_урока['video']['название']} — посмотрел, теперь решай задания!")

st.divider()

# ── Задания урока ─────────────────────────────────────────────────
tasks = данные_урока["tasks"]

for i, task in enumerate(tasks):
    with st.container(border=True):
        st.markdown(f"**Задание {i + 1} из {len(tasks)}**")
        показать_картинку(task)
        st.write(task["question"])

        if task["type"] == "choice":
            ans = st.radio("Выбери ответ:", task["options"], key=f"ans{i}", index=None)
        else:
            ans = st.text_input("Напиши свой ответ:", key=f"ans{i}")
        st.session_state.answers[i] = ans

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🤔 Подсказка Алены", key=f"hint{i}"):
                вопрос = (
                    f"Урок: {lesson}. Задание: {task['question']}. "
                    f"Ученик ответил: {ans or 'ещё не ответил'}. "
                    "Объясни первокласснику, как решать, простыми словами, "
                    "не называя правильный ответ. Максимум 3 предложения. Отвечай по-русски."
                )
                try:
                    st.info(ask_tutor("", [{"role": "user", "content": вопрос}]))
                except Exception:
                    st.info("Алена сейчас не может ответить. Попробуй ещё раз через минутку.")
        with col2:
            if task.get("hint") and st.session_state.checked:
                st.caption(f"💡 {task['hint']}")

# ── Проверка контрольной ──────────────────────────────────────────
if st.button("✅ Проверить работу", type="primary", use_container_width=True):
    st.session_state.checked = True
    верно = 0
    for i, task in enumerate(tasks):
        ответ = (st.session_state.answers.get(i) or "").strip().lower()
        if ответ == str(task["answer"]).strip().lower():
            верно += 1
            st.success(f"Задание {i + 1}: верно! ⭐")
        else:
            st.error(f"Задание {i + 1}: неверно. Правильный ответ: {task['answer']}")

    всего = len(tasks)
    звёздочки = "⭐" * max(1, верно * 5 // всего)
    st.markdown(f"### Результат: {верно} из {всего} {звёздочки}")

    with open("progress.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(
            {
                "дата": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
                "предмет": course,
                "урок": lesson,
                "верно": верно,
                "всего": всего,
            },
            ensure_ascii=False,
        ) + "\n")

# ── Журнал для родителей ─────────────────────────────────────────
with st.sidebar.expander("📋 Журнал для родителей"):
    try:
        строки = open("progress.jsonl", encoding="utf-8").readlines()
        for строка in reversed(строки[-10:]):
            rec = json.loads(строка)
            st.write(f"{rec['дата']} — {rec['предмет']}, «{rec['урок']}»: {rec['верно']}/{rec['всего']}")
    except FileNotFoundError:
        st.write("Пока пусто — пройдите первый урок!")
