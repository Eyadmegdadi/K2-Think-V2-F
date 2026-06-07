import asyncio
import os
import tempfile

import edge_tts

from voice.utils.text_cleanup import clean_for_speech


ARABIC_SERVER_VOICES = [
    "ar-SA-ZariyahNeural",
    "ar-SA-HamedNeural",
    "ar-AE-FatimaNeural",
    "ar-EG-SalmaNeural",
]


def select_server_arabic_voice(preferred=None):
    if preferred and preferred in ARABIC_SERVER_VOICES:
        return preferred
    return ARABIC_SERVER_VOICES[0]


def synthesize_tts_bytes(text: str, lang: str = "en", preferred_voice: str | None = None):
    cleaned = clean_for_speech(text, lang)
    if not cleaned:
        raise ValueError("No speechable text after cleanup.")

    if lang == "ar":
        voice = select_server_arabic_voice(preferred_voice)
    else:
        voice = os.environ.get("VOICE_ENGLISH_SERVER_VOICE", "en-US-JennyNeural")

    async def _render():
        communicate = edge_tts.Communicate(cleaned, voice=voice, rate="-5%" if lang == "ar" else "+0%")
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            temp_path = tmp.name
        try:
            await communicate.save(temp_path)
            with open(temp_path, "rb") as handle:
                return handle.read(), voice, cleaned
        finally:
            try:
                os.remove(temp_path)
            except OSError:
                pass

    return asyncio.run(_render())
