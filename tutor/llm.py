import requests
from .helpers import secret

API_URL = "https://api.aistudio.giga.chat/v1/chat/completions"
MODEL = "GigaChat-4-37B-A4B"  # компактная и быстрая — для репетитора хватает

def ask_tutor(system_prompt: str, history: list) -> str:
    """history — список {'role': 'user'/'assistant', 'content': ...}"""
    messages = [{"role": "system", "content": system_prompt}]
    messages += [{"role": m["role"], "content": m["content"]} for m in history[-8:]]
    r = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {secret('GIGACHAT_CREDENTIALS').strip()}",
            "Content-Type": "application/json",
        },
        json={"model": MODEL, "messages": messages},
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]
