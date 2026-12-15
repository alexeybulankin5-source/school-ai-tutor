import io, wave, requests
from .helpers import secret

def _pcm(wav_bytes: bytes) -> tuple[bytes, int]:
    """Отделяет голый PCM от WAV-заголовка и возвращает частоту."""
    with wave.open(io.BytesIO(wav_bytes)) as w:
        return w.readframes(w.getnframes()), w.getframerate()

def _extract(payload) -> list[str]:
    """Достаёт тексты из любой формы ответа STT."""
    if isinstance(payload, str):
        return [payload]
    result = payload.get("result", payload) if isinstance(payload, dict) else payload
    if isinstance(result, str):
        return [result]
    if isinstance(result, dict):
        result = [result]
    texts = []
    for chunk in result:
        if isinstance(chunk, str):
            texts.append(chunk)
        elif isinstance(chunk, dict):
            if "normalizedText" in chunk:
                texts.append(chunk["normalizedText"])
            elif "text" in chunk:
                texts.append(chunk["text"])
            elif chunk.get("alternatives"):
                alt = chunk["alternatives"][0]
                texts.append(alt["text"] if isinstance(alt, dict) else str(alt))
    return texts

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
    return " ".join(_extract(r.json())).strip()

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
