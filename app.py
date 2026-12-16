import json
import datetime
import urllib.parse
import streamlit as st
import streamlit.components.v1 as components

from tutor.lessons import COURSES
from tutor.llm import ask_tutor
from tutor.voice import recognize, synthesize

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


def озвучить(текст: str, autoplay: bool = True):
    """Сначала пробуем SpeechKit, при сбое — голос браузера."""
    try:
        st.audio(synthesize(текст), format="audio/ogg", autoplay=autoplay)
        return
    except Exception:
        st.caption("SpeechKit недоступен, говорит голос браузера.")
    безопасный = json.dumps(текст, ensure_ascii=False)
    html = f"""
    <script>
      const фраза = new SpeechSynthesisUtterance({безопасный});
      фраза.lang = 'ru-RU';
      фраза.rate = 0.9;
      speechSynthesis.cancel();
      speechSynthesis.speak(фраза);
    </script>
    """
    components.html(html, height=0)


def вопрос_к_алене(lesson, task, сказал):
    return (
        f"Урок: {lesson}. Задание: {task['question']}. "
        f"Ученик ответил: {сказал or 'ещё не ответил'}. "
        "Объясни первокласснику, как решать, простыми словами, "
        "не называя правильный ответ. Максимум 3 предложения. Отвечай по-русски."
    )


# ── Выбор предмета и урока ─────────────────────────────────────────
course = st.sidebar.selectbox("Предмет", list(COURSES))
уроки = COURSES[course]
lesson = st.sidebar.radio("Урок", [l["title"] for l in уроки])
current = f"{course}/{lesson}"
данные_урока = next(l for l in уроки if l["title"] == lesson)

if st.session_state.get("current") != current:
    st.session_state.current = current
    st.session_state.answers = {}
    st.session_state.checked = False

st.header(lesson)

if данные_урока.get("video"):
    показать_видео(данные_урока["video"]["url"])
    st.caption(f"🎬 {данные_урока['video']['название']} — посмотрел, теперь решай задания!")

st.divider()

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
                try:
                    ответ = ask_tutor("", [{"role": "user", "content": вопрос_к_алене(lesson, task, ans)}])
                    st.info(ответ)
                    озвучить(ответ)
                except Exception:
                    st.info("Алена сейчас не может ответить. Попробуй ещё раз через минутку.")
        with col2:
            if st.button("🔊 Послушать задание", key=f"tts{i}"):
                озвучить(task["question"])

        with st.expander("🎙️ Спросить Алёну голосом"):
            аудио = st.audio_input("Нажми на микрофон и спроси:", key=f"mic{i}")
            if аудио is not None:
                байты = аудио.getvalue()
                if st.session_state.get(f"mic_bytes{i}") != байты:
                    st.session_state[f"mic_bytes{i}"] = байты
                    сказал = None
                    try:
                        сказал = recognize(байты)
                    except Exception:
                        st.caption("Распознавание не сработало. Попробуй ещё раз.")
                    st.session_state[f"сказал{i}"] = сказал
                    if сказал:
                        текст = (
                            f"Урок: {lesson}. Задание: {task['question']}. "
                            f"Ученик спросил голосом: «{сказал}». "
                            "Ответь первокласснику по-русски, простыми словами, "
                            "не называя правильный ответ. Максимум 3 предложения."
                        )
                        try:
                            st.session_state[f"ответ{i}"] = ask_tutor("", [{"role": "user", "content": текст}])
                        except Exception:
                            st.session_state[f"ответ{i}"] = "Алена сейчас не может ответить. Попробуй ещё раз через минутку."
                    else:
                        st.session_state[f"ответ{i}"] = "Я не расслышала. Нажми на микрофон и скажи ещё раз."

                if st.session_state.get(f"сказал{i}"):
                    st.write(f"Ты сказала: **{st.session_state[f'сказал{i}']}**")
                if st.session_state.get(f"ответ{i}"):
                    st.info(st.session_state[f"ответ{i}"])
                    озвучить(st.session_state[f"ответ{i}"])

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

# ── Видеотека РЭШ ─────────────────────────────────────────────────
with st.expander("📺 Видеотека РЭШ — уроки без рекламы прямо здесь"):
    st.markdown(
        "[Каталог уроков 1 класса](https://resh.edu.ru/class/1/) — "
        "откройте нужный урок, скопируйте адрес из браузера и вставьте ниже."
    )
    ссылка_реш = st.text_input("Ссылка на урок РЭШ:", key="resh_link")
    if ссылка_реш and "resh.edu.ru" in ссылка_реш:
        components.iframe(ссылка_реш, width=640, height=520, scrolling=True)
        st.link_button("Открыть урок в новой вкладке", ссылка_реш)
    elif ссылка_реш:
        st.caption("Пока умею вставлять только ссылки с resh.edu.ru")

# ── Журнал для родителей ─────────────────────────────────────────
with st.sidebar.expander("📋 Журнал для родителей"):
    try:
        строки = open("progress.jsonl", encoding="utf-8").readlines()
        for строка in reversed(строки[-10:]):
            rec = json.loads(строка)
            st.write(f"{rec['дата']} — {rec['предмет']}, «{rec['урок']}»: {rec['верно']}/{rec['всего']}")
    except FileNotFoundError:
        st.write("Пока пусто — пройдите первый урок!")
