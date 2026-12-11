import os

def secret(key: str) -> str:
    """Читает секрет из st.secrets (Streamlit Cloud) или из env (Colab)."""
    try:
        import streamlit as st
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.environ[key]

def log_dialog(entry: dict):
    """Простой лог для родителей: одна строка JSON на событие."""
    import json, time, pathlib
    path = pathlib.Path("logs")
    path.mkdir(exist_ok=True)
    entry["ts"] = time.strftime("%Y-%m-%d %H:%M")
    with open(path / "dialog.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
