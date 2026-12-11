import requests
from .helpers import secret

def recognize(wav_bytes: bytes) -> str:
    """Речь -> текст. Лимит синхронного API: до 60 секунд."""
    r = requests.post(
        "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize",
        headers={"Authorization": f"Api-Key {secret('YC_API_KEY')}"},
        params={"lang": "ru-RU", "folderId": secret("YC_FOLDER_ID")},
        data=wav_bytes,
    )
    r.raise_for_status()
    texts = []
    for chunk in r.json()["result"]:
        if "normalizedText" in chunk:
            texts.append(chunk["normalizedText"])
        elif chunk.get("alternatives"):
            texts.append(chunk["alternatives"][0]["text"])
    return " ".join(texts).strip()

def synthesize(text: str) -> bytes:
    """Текст -> голос (формат OggOpus, его играют все браузеры)."""
    r = requests.post(
        "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize",
        headers={"Authorization": f"Api-Key {secret('YC_API_KEY')}"},
        data={
            "text": text,
            "lang": "ru-RU",
            "voice": "alena",
            "format": "oggopus",
            "folderId": secret("YC_FOLDER_ID"),
        },
    )
    r.raise_for_status()
    return r.content
