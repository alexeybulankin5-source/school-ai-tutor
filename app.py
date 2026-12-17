# -*- coding: utf-8 -*-
import json
import datetime
import urllib.parse
import streamlit as st
import streamlit.components.v1 as components

from tutor.curriculum import ПРОГРАММА
from tutor.llm import ask_tutor
from tutor.voice import recognize, synthesize

st.set_page_config(page_title="Репетитор-ИИ", page_icon="📚", layout="wide")
st.title("📚 Репетитор-ИИ — первый класс")
st.caption("Уроки, контрольные и подсказки Алены. Все работы сохраняются для родителей.")

def показать_картинку(task):
    if task.get("картинка"):
        st.image(task["картинка"], width=280)
    elif task.get("эмодзи"):
        st.markdown(f"<div style='font-size:56px'>{task['эмодзи']}</div>", unsafe_allow_html=True)

def озвучить(текст, autoplay=True):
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

def вопрос_к_алене(урок, task, сказал):
    return (
        f"Урок: {урок}. Задание: {task['вопрос']}. "
        f"Ученик ответил: {сказал or 'ещё не ответил'}. "
        "Объясни первокласснику, как решать, простыми словами, "
        "не называя правильный ответ. Максимум 3 предложения. Отвечай по-русски."
    )

раздел = st.sidebar.radio("Раздел", ["📖 Уроки", "📋 Журнал"])

if раздел == "📖 Уроки":
    предмет = st.sidebar.selectbox("Предмет", list(ПРОГРАММА))
    четверти = ПРОГРАММА[предмет]
    имя_четверти = st.sidebar.selectbox("Четверть", [f"{i+1} четверть" for i in range(len(четверти))])
    уроки = четверти[int(имя_четверти[0]) - 1]
    урок = st.sidebar.selectbox("Урок", [f"{i+1}. {u['название']}" for i, u in enumerate(уроки)])
    данные = уроки[int(урок.split(".")[0]) - 1]
    current = f"{предмет}/{имя_четверти}/{урок}"
    if st.session_state.get("current") != current:
        st.session_state.current = current
        st.session_state.answers = {}
    st.header(f"{данные['эмодзи']} {данные['название']}")
    if данные.get("текст"):
        st.write(данные["текст"])
    st.divider()
    tasks = данные.get("задания", [])

    with st.expander("🗺️ Годовой план — что проходим по четвертям"):
        for п, ч in ПРОГРАММА.items():
            st.markdown(f"**{п}**")
            for n, кварт in enumerate(ч, 1):
                st.write(f"Четверть {n}: " + ", ".join(у["название"] for у in кварт))
    st.divider()

    for i, task in enumerate(tasks):
        with st.container(border=True):
            st.markdown(f"**Задание {i + 1} из {len(tasks)}**")
            показать_картинку(task)
            st.write(task["вопрос"])
            if task["тип"] == "choice":
                ans = st.radio("Выбери ответ:", task["варианты"], key=f"ans{i}", index=None)
            elif task["тип"] == "input":
                ans = st.text_input("Напиши свой ответ:", key=f"ans{i}")
            else:
                ans = None
                st.info(task.get("подсказка", "Расскажи вслух — это тоже ответ!"))
            st.session_state.answers[i] = ans
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🤔 Подсказка Алены", key=f"hint{i}"):
                    try:
                        ответ = ask_tutor("", [{"role": "user", "content": вопрос_к_алене(данные["название"], task, ans)}])
                        st.info(ответ)
                        озвучить(ответ)
                    except Exception:
                        st.info("Алёна сейчас не может ответить. Попробуй ещё раз через минутку.")
            with col2:
                if st.button("🔊 Послушать задание", key=f"tts{i}"):
                    озвучить(task["вопрос"])
            with st.expander("🎙️ Спросить Алёну голосом"):
                аудио = st.audio_input("Нажми на микрофон и спроси:", key=f"mic{i}")
                if аудио is not None and st.session_state.get(f"mic_bytes{i}") != аудио.getvalue():
                    st.session_state[f"mic_bytes{i}"] = аудио.getvalue()
                    сказал = None
                    try:
                        сказал = recognize(аудио.getvalue())
                    except Exception:
                        st.caption("Распознавание не сработало. Попробуй ещё раз.")
                    if сказал:
                        текст = (f"Урок: {данные['название']}. Задание: {task['вопрос']}. "
                                 f"Ученик спросил голосом: «{сказал}». Ответь первокласснику "
                                 "по-русски, простыми словами, не называя правильный ответ. Максимум 3 предложения.")
                        try:
                            st.session_state[f"ответ{i}"] = ask_tutor("", [{"role": "user", "content": текст}])
                        except Exception:
                            st.session_state[f"ответ{i}"] = "Алёна сейчас не может ответить. Попробуй ещё раз через минутку."
                    else:
                        st.session_state[f"ответ{i}"] = "Я не расслышала. Нажми на микрофон и скажи ещё раз."
                if st.session_state.get(f"ответ{i}"):
                    st.info(st.session_state[f"ответ{i}"])
                    озвучить(st.session_state[f"ответ{i}"])

    if st.button("✅ Проверить работу", type="primary", use_container_width=True):
        верно, всего = 0, 0
        for i, task in enumerate(tasks):
            if task["тип"] not in ("choice", "input"):
                continue
            всего += 1
            ответ = (st.session_state.answers.get(i) or "").strip().lower()
            if task["тип"] == "choice":
                прав = str(task["варианты"][int(task["ответ"])])
                ок = (ответ == прав.strip().lower()
                      or ответ == str(task["ответ"]).strip().lower())
            else:
                прав = str(task["ответ"])
                ок = (ответ == прав.strip().lower())
            if ок:
                верно += 1
                st.success(f"Задание {i + 1}: верно! ⭐")
            else:
                st.error(f"Задание {i + 1}: неверно. Правильный ответ: {прав}")
        if всего:
            st.markdown(f"### Результат: {верно} из {всего} {'⭐' * max(1, верно * 5 // всего)}")
            with open("progress.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"дата": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
                                    "предмет": предмет, "урок": данные["название"],
                                    "верно": верно, "всего": всего}, ensure_ascii=False) + "\n")

elif раздел == "📋 Журнал":
    st.header("📋 Журнал для родителей")
    try:
        строки = open("progress.jsonl", encoding="utf-8").readlines()
        for строка in reversed(строки[-20:]):
            rec = json.loads(строка)
            st.write(f"{rec['дата']} — {rec['предмет']}, «{rec['урок']}»: {rec['верно']}/{rec['всего']}")
    except FileNotFoundError:
        st.write("Пока пусто — пройдите первый урок!")

# ═══ Детская тема ═══
import streamlit as _st

_ТЕМА = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;700;800&display=swap');

html, body, .stApp {
    background: linear-gradient(135deg, #e0f7ff 0%, #fff9e6 45%, #ffe6f2 100%);
    font-family: 'Baloo 2', 'Comic Sans MS', cursive;
}
header[data-testid="stHeader"] { background: transparent; }

/* ── Сайдбар: тёплая панель выбора ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #fff8e7 0%, #e8f7ff 100%);
    border-right: 4px solid #ffd54f;
    border-radius: 0 28px 28px 0;
}
[data-testid="stSidebar"] * { font-weight: 600; }

/* ── Заголовки: разноцветные и крупные ── */
h1 { color: #ff6f91; font-weight: 800; text-align: center; }
h2 { color: #7c4dff; font-weight: 700; }
h3 { color: #ff8a65; font-weight: 700; }

/* ── Кнопки: сочные, с «пружинкой» ── */
.stButton > button {
    border: none; border-radius: 24px; padding: .65rem 1.3rem;
    font-weight: 700; font-size: 1.05rem; color: #4a2c00;
    background: linear-gradient(135deg, #ffe082, #ff8a65);
    box-shadow: 0 4px 0 #f4a300;
    transition: transform .12s ease;
}
.stButton > button:hover { transform: translateY(-2px) scale(1.03); }
.stButton > button:active { transform: translateY(2px); box-shadow: 0 1px 0 #f4a300; }
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #66bb6a, #2e7d32); color: white;
    box-shadow: 0 4px 0 #1b5e20;
}
.stButton > button[kind="secondary"] {
    background: linear-gradient(135deg, #90caf9, #5c6bc0); color: white;
    box-shadow: 0 4px 0 #3949ab;
}

/* ── Поля ввода: мягкие скругления ── */
.stTextInput input, .stTextArea textarea {
    border: 2px solid #ffd54f; border-radius: 16px;
    font-size: 1.15rem; font-weight: 600;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #ff8a65; box-shadow: 0 0 0 3px rgba(255,138,101,.25);
}

/* ── Варианты ответов: карточки ── */
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label {
    background: rgba(255,255,255,.85); border: 2px solid transparent;
    border-radius: 14px; padding: 7px 12px; transition: border-color .15s;
}
[data-testid="stRadio"] label:hover, [data-testid="stCheckbox"] label:hover {
    border-color: #ffd54f;
}

/* ── Метрики и успех: светлые плитки ── */
[data-testid="stMetric"] {
    background: white; border-radius: 18px; padding: 12px;
    box-shadow: 0 4px 14px rgba(255,170,60,.28);
}
[data-testid="stProgress"] > div > div > div > div {
    background: linear-gradient(90deg, #ff6f91, #ffd54f, #66bb6a);
}

/* ── Экспандер (годовой план) ── */
[data-testid="stExpander"] {
    background: rgba(255,255,255,.75); border-radius: 18px;
    border: 2px dashed #ffd54f;
}

/* ── Аудио и разделители ── */
[data-testid="stAudio"] { border-radius: 16px; }
hr { border-top: 3px dashed #ffd54f; opacity: .6; }
</style>
"""
_st.markdown(_ТЕМА, unsafe_allow_html=True)
