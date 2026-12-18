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
    """Праздничный баннер: салют при 100%, звёзды при 80%+."""
    доля = (верно / всего) if всего else 0
    if всего and доля >= 0.999:
        заголовок, набор = "Ты — чемпион! 🏆", ["🎉", "🎊", "⭐", "🎈", "🥳", "✨"]
    elif всего and доля >= 0.8:
        заголовок, набор = "Почти идеально! ⭐", ["⭐", "🌟", "🎈", "✨"]
    else:
        return
    кусочки = " ".join(
        f'<span style="left:{random.randint(2, 98)}%;'
        f'animation-delay:{random.uniform(0, 2):.1f}s;'
        f'font-size:{random.randint(22, 44)}px">{random.choice(набор)}</span>'
        for _ in range(40))
    st.markdown(
        f'<div class="confetti-wrap"><div class="confetti-title">{заголовок}</div>{куски}</div>'
        '<style>'
        '.confetti-wrap{position:relative;text-align:center;padding:16px;border-radius:20px;'
        'background:linear-gradient(135deg,#ffe082,#ffab91);margin:10px 0;overflow:hidden;}'
        '.confetti-title{font-size:1.6rem;font-weight:800;color:#4a148c;position:relative;z-index:2;}'
        '.confetti-wrap span{position:absolute;top:-40px;animation:падение 2.6s linear infinite;}'
        '@keyframes падение{to{transform:translateY(360px) rotate(360deg);opacity:0;}}'
        '</style>',
        unsafe_allow_html=True)


def гонка_на_время():
    st.subheader("🔢 Гонка на время")
    st.caption("Сколько примеров решишь за минуту? Рекорд запоминается!")
    s = st.session_state

    if s.get("гонка_финиш"):
        счёт = s.get("гонка_счёт", 0)
        старый = s.get("гонка_рекорд", 0)
        s["гонка_рекорд"] = max(старый, счёт)
        st.info(f"⏰ Время вышло! Результат: {счёт}. Рекорд: {s['гонка_рекорд']}")
        if счёт > старый and счёт > 0:
            st.balloons()
        if st.button("🔄 Ещё раз"):
            for к in ("гонка_финиш", "гонка_конец", "гонка_счёт",
                      "гонка_а", "гонка_б", "гонка_знак"):
                s.pop(к, None)
            st.rerun()
        return

    if not s.get("гонка_конец"):
        st.markdown(f"🏆 Рекорд: **{s.get('гонка_рекорд', 0)}**")
        if st.button("🚀 Старт!"):
            s["гонка_конец"] = time.time() + 60
            s["гонка_счёт"] = 0
            s["гонка_а"] = random.randint(1, 10)
            s["гонка_б"] = random.randint(1, 10)
            s["гонка_знак"] = random.choice("+-")
            st.rerun()
        return

    @st.fragment(run_every=1)
    def тик_таймера():
        конец = s.get("гонка_конец")
        if конец is None:
            return
        ост = конец - time.time()
        if ост <= 0:
            s["гонка_финиш"] = True
            s["гонка_конец"] = None
            _записать_прогресс("гонка", s.get("гонка_счёт", 0), s.get("гонка_счёт", 0))
            st.rerun()
        st.markdown(f"### ⏱ Осталось: {max(0, int(ост))} сек | "
                    f"Счёт: **{s.get('гонка_счёт', 0)}**")
    тик_таймера()

    а, б, знак = s["гонка_а"], s["гонка_б"], s["гонка_знак"]
    правильный = а + б if знак == "+" else abs(а - б)
    ответ = st.text_input(f"Сколько будет {а} {знак} {б}?", key="гонка_ввод")
    if st.button("Ответить"):
        if (ответ or "").strip() == str(правильный):
            s["гонка_счёт"] = s.get("гонка_счёт", 0) + 1
            st.toast("Верно! ⭐")
        else:
            st.toast(f"Правильный ответ: {правильный}")
        s["гонка_а"] = random.randint(1, 10)
        s["гонка_б"] = random.randint(1, 10)
        s["гонка_знак"] = random.choice("+-")
        del st.session_state["гонка_ввод"]
        st.rerun()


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
