import json
from pathlib import Path
import streamlit as st
from tutor.llm import ask_tutor
from tutor.speech import recognize, synthesize
from tutor.helpers import log_dialog

st.set_page_config(page_title="Репетитор-ИИ", page_icon="📚")

@st.cache_data
def load_curriculum():
    return {f.stem: json.loads(f.read_text(encoding="utf-8"))
            for f in Path("curriculum").glob("*.json")}

curriculum = load_curriculum()

with st.sidebar:
    st.title("📚 Репетитор-ИИ")
    lesson_key = st.selectbox("Выбери урок", list(curriculum.keys()))
    st.divider()
    st.caption("Все вопросы логируются для родителей")

lesson = curriculum[lesson_key]
system_prompt = (
    f"Ты — добрый терпеливый репетитор для ребёнка {lesson['grade']} класса. "
    f"Предмет: {lesson['subject']}. Тема урока: {lesson['title']}. "
    f"Цели урока по программе: {', '.join(lesson['goals'])}. "
    f"Правила: объясняй просто, на бытовых примерах; НЕ выдавай готовый ответ — "
    f"наводящими вопросами подводи ребёнка к решению сам; "
    f"отвечай максимум 2-3 короткими предложениями; хвали за попытку."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

def handle_question(text: str):
    st.session_state.messages.append({"role": "user", "content": text})
    with st.chat_message("user"):
        st.write(text)
    answer = ask_tutor(system_prompt, st.session_state.messages)
    st.session_state.messages.append({"role": "assistant", "content": answer})
    log_dialog({"who": "child", "q": text, "a": answer, "lesson": lesson_key})
    with st.chat_message("assistant"):
        st.write(answer)
        st.audio(synthesize(answer), format="audio/ogg")

# Голос
audio = st.audio_input("Говори сюда", sample_rate=16000)
if audio:
    text = recognize(audio.getbuffer())
    if text:
        st.info(f"Ты сказала: {text}")
        handle_question(text)
    else:
        st.warning("Не расслышал. Попробуй ещё раз, говорить можно по 10-20 секунд.")

# Текст
if user_text := st.chat_input("Или напиши вопрос"):
    handle_question(user_text)

# Показ прошлых сообщений при перерисовке страницы
for m in st.session_state.messages[:-2]:
    with st.chat_message(m["role"]):
        st.write(m["content"])
