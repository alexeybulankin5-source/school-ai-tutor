from gigachat import GigaChat
from .helpers import secret

_client = None

def get_client() -> GigaChat:
    global _client
    if _client is None:
        _client = GigaChat(
            credentials=secret("GIGACHAT_CREDENTIALS"),
            scope="GIGACHAT_API_PERS",
            verify_ssl_certs=False,  # MVP. Потом подключим сертификат Минцифры
        )
    return _client

def ask_tutor(system_prompt: str, history: list) -> str:
    """history — список {'role': 'user'/'assistant', 'content': ...}"""
    giga = get_client()
    messages = [{"role": "system", "content": system_prompt}]
    messages += [{"role": m["role"], "content": m["content"]} for m in history[-8:]]
    resp = giga.chat(messages)
    return resp.choices[0].message.content
