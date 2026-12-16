import io
import wave
from array import array

import requests
import streamlit as st

STT_URL = "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize"
TTS_URL = "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize"


def _секрет(*имена):
    for имя in имена:
        if имя in st.secrets:
            return st.secrets[имена]
    return None


def _ключ():
    ключ = _секрет("YANDEX_API_KEY", "YC_API_KEY", "SPEECHKIT_API_KEY")
    if not ключ:
        raise RuntimeError("В Secrets нет ключа SpeechKit — добавьте YANDEX_API_KEY")
    return str(ключ).strip()


def _папка():
    return _секрет("YANDEX_FOLDER_ID", "YC_FOLDER_ID")


@st.cache_data(show_spinner=False)
def synthesize(текст: str) -> bytes:
    """Озвучивает текст голосом алисы-ассистента, возвращает ogg-звук."""
    данные = {
        "text": текст,
        "lang": "ru-RU",
        "voice": _секрет("YANDEX_VOICE") or "alyss",
        "format": "oggopus",
    }
    папка = _папка()
    if папка:
        данные["folderId"] = str(папка)
    r = requests.post(
        TTS_URL,
        headers={"Authorization": f"Api-Key {_ключ()}"},
        data=данные,
        timeout=30,
    )
    r.raise_for_status()
    return r.content


def recognize(wav_bytes: bytes) -> str:
    """Превращает запись с микрофона (WAV) в текст."""
    w = wave.open(io.BytesIO(wav_bytes))
    частота = w.getframerate()
    frames = w.readframes(w.getnframes())
    if w.getnchannels() > 1:
        frames = array("h", frames)[:: w.getnchannels()].tobytes()
    w.close()

    параметры = {"lang": "ru-RU", "format": "lpcm", "sampleRateHertz": частота}
    папка = _папка()
    if папка:
        параметры["folderId"] = str(папка)
    r = requests.post(
        STT_URL,
        params=параметры,
        headers={"Authorization": f"Api-Key {_ключ()}"},
        data=frames,
        timeout=30,
    )
    if not r.ok:
        raise RuntimeError(f"SpeechKit: {r.status_code} {r.text[:200]}")
    return r.json().get("result", "")
