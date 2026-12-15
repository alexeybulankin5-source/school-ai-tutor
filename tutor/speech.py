import io, wave, requests
from .helpers import secret

def _pcm(wav_bytes: bytes) -> tuple[bytes, int]:
    """Отделяет голый PCM от WAV-заголовка и возвращает частоту."""
    with wave.open(io.BytesIO(wav_bytes)) as w:
        return w.readframes(w.getnframes()), w.getframerate()

def recognize(wav_bytes: bytes) -> str:
    """Речь -> текст. Синхронный STT ждёт PCM без WAV-заголовка."""
    pcm, rate = _pcm(wav_bytes)
    r = requests.post(
        "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize",
        headers={"Authorization": f"Api-Key {secret('YC_API_KEY')}"},
        params={
            "lang": "ru-RU",
            "folderId": secret("YC_FOLDER_ID"),
            "format": "lpcm",
            "sampleRateHertz": rate,
        },
        data=pcm,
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
