# tutor/arcade.py — праздник, гонка на время и страница родителей
import json, os, random, time
from datetime import date

import streamlit as st

ПУТЬ_ПРОГРЕССА = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "progress.jsonl")


def _записать_прогресс(источник, верно, всего):
    try:
        запись = {"дата": date.today().isoformat(), "источник": источник,
                  "верно": верно, "всего": всего}
        with open(ПУТЬ_ПРОГРЕССА, "a", encoding="utf-8") as ф:
            ф.write(json.dumps(запись, ensure_ascii=False) + "\n")
    except Exception:
        pass


def конфетти(верно, всего):
    """Награда за задания. Ничего не может уронить урок: все ошибки гасятся."""
    try:
        import random
        верно, всего = int(верно), int(всего)
        if всего <= 0:
            return
        if верно >= всего:
            заголовок, цвет = "Всё верно! Отличная работа! ⭐", "#449944"
        elif верно > 0:
            заголовок, цвет = "Хорошо! " + str(верно) + " из " + str(всего) + " ⭐", "#3366AA"
        else:
            заголовок, цвет = "Попробуем ещё раз", "#AA5555"
        части = "".join(
            '<span class="c" style="left:%d%%;background:%s;animation-delay:%.1fs"></span>'
            % (random.randint(0, 96),
               random.choice(["#D64545", "#3366AA", "#E7B10A", "#449944"]),
               random.random() * 1.5)
            for _ in range(40))
        стиль = ('<style>@keyframes fall {0% {transform: translateY(-30px); opacity: 1;}'
                 '100% {transform: translateY(110vh); opacity: 0;}}'
                 '.confetti-wrap {text-align: center; padding: 12px;}'
                 '.confetti-title {font-size: 24px; font-weight: bold; color:' + цвет + ';}'
                 '.c {position: fixed; top: -20px; width: 10px; height: 14px;'
                 'animation: fall 3s linear forwards;}</style>')
        html = (стиль + '<div class="confetti-wrap">'
                '<div class="confetti-title">' + заголовок + '</div>'
                + части + '</div>')
        st.markdown(html, unsafe_allow_html=True)
    except Exception:
        pass  # награда не отображается, но урок продолжает работать


def _сгенерировать_пример():
    """Пример под уровень: дошкольник — плюс до 10,
    1 класс — плюс и минус до 10, старшие — до 20 и умножение."""
    класс = st.session_state.get("выбранный_класс", "1 класс")
    if класс == "🍎 Дошкольник":
        return random.randint(1, 5), random.randint(1, 5), "+"
    if класс == "1 класс":
        а, б = random.randint(1, 10), random.randint(1, 10)
        знак = random.choice("+-")
        if знак == "-" and б > а:
            а, б = б, а
        return а, б, знак
    знак = random.choice("+-×")
    if знак == "×":
        return random.randint(2, 9), random.randint(2, 5), знак
    а, б = random.randint(2, 20), random.randint(2, 20)
    if знак == "-" and б > а:
        а, б = б, а
    return а, б, знак


def _вычислить(а, б, знак):
    if знак == "+":
        return а + б
    if знак == "×":
        return а * б
    return abs(а - б)

def _гонка_старт():
    s = st.session_state
    s["гонка_конец"] = time.time() + 60
    s["гонка_счёт"] = 0
    s["гонка_номер"] = 0
    s["гонка_а"], s["гонка_б"], s["гонка_знак"] = _сгенерировать_пример()
    st.rerun()


def _гонка_заново():
    for к in ("гонка_финиш", "гонка_конец", "гонка_счёт", "гонка_номер",
              "гонка_а", "гонка_б", "гонка_знак"):
        st.session_state.pop(к, None)
    st.rerun()


def _гонка_ответ():
    s = st.session_state
    номер = s.get("гонка_номер", 0)
    ответ = (s.get(f"гонка_ввод_{номер}") or "").strip()
    if not ответ:
        return
    а, б, знак = s["гонка_а"], s["гонка_б"], s["гонка_знак"]
    правильный = _вычислить(а, б, знак)
    if ответ == str(правильный):
        s["гонка_счёт"] = s.get("гонка_счёт", 0) + 1
        s["гонка_браво"] = True
    else:
        s["гонка_подсказка"] = правильный
    s["гонка_номер"] = номер + 1
    s["гонка_а"], s["гонка_б"], s["гонка_знак"] = _сгенерировать_пример()


@st.fragment(run_every=1)
def _гонка_экран():
    s = st.session_state
    if s.pop("гонка_браво", False):
        st.toast("Верно! ⭐")
    подсказка = s.pop("гонка_подсказка", None)
    if подсказка is not None:
        st.toast(f"Правильный ответ: {подсказка}")
    if not s.get("гонка_финиш"):
        конец = s.get("гонка_конец")
        if конец is not None and конец - time.time() <= 0:
            счёт = s.get("гонка_счёт", 0)
            старый = s.get("гонка_рекорд", 0)
            s["гонка_рекорд"] = max(старый, счёт)
            s["гонка_новый_рекорд"] = счёт > старый
            _записать_прогресс("гонка", счёт, счёт)
            s["гонка_финиш"] = True
    if s.get("гонка_финиш"):
        st.info(f"⏰ Время вышло! Результат: {s.get('гонка_счёт', 0)}. "
                f"Рекорд: {s.get('гонка_рекорд', 0)}")
        if s.pop("гонка_новый_рекорд", False):
            st.balloons()
        st.button("🔄 Ещё раз", on_click=_гонка_заново)
        return
    конец = s.get("гонка_конец")
    if конец is None:
        st.markdown(f"🏆 Рекорд: **{s.get('гонка_рекорд', 0)}**")
        st.button("🚀 Старт!", on_click=_гонка_старт)
        return
    st.markdown(f"### ⏱ Осталось: {max(0, int(конец - time.time()))} сек | "
                f"Счёт: **{s.get('гонка_счёт', 0)}**")
    а, б, знак = s["гонка_а"], s["гонка_б"], s["гонка_знак"]
    правильный = _вычислить(а, б, знак)
    номер = s.get("гонка_номер", 0)
    st.text_input(f"Сколько будет {а} {знак} {б}?",
                  key=f"гонка_ввод_{номер}", on_change=_гонка_ответ)
    st.button("Ответить", on_click=_гонка_ответ)


def гонка_на_время():
    st.subheader("🔢 Гонка на время")
    st.caption("Сколько примеров решишь за минуту? Рекорд запоминается!")
    _гонка_экран()


def _извлечь(з, *ключи):
    for к in ключи:
        if к in з:
            return з[к]
    return None


def страница_родителей():
    st.subheader("📈 Как идут дела")
    записи = []
    if os.path.exists(ПУТЬ_ПРОГРЕССА):
        for строка in open(ПУТЬ_ПРОГРЕССА, encoding="utf-8"):
            try:
                записи.append(json.loads(строка))
            except Exception:
                pass
    if not записи:
        st.info("Данных пока нет — порешайте задания, и здесь появится прогресс.")
        return
    по_дням = {}
    for з in записи:
        д = str(_извлечь(з, "дата", "date") or "")[:10]
        вер = _извлечь(з, "верно", "correct", "правильных") or 0
        по_дням[д] = по_дням.get(д, 0) + int(вер)
    st.bar_chart(по_дням)
    st.caption(f"Всего записей: {len(записи)}")
    with st.expander("Журнал: последние 10 записей"):
        for з in записи[-10:]:
            st.write(з)
