import os


def get_voice_config():
    return {
        "tts": {
            "serverUrl": os.environ.get("VOICE_TTS_URL", "/api/speak"),
            "serverEnabled": os.environ.get("VOICE_TTS_SERVER_ENABLED", "1") != "0",
            "fallbackArabicVoices": [
                "ar-EG-SalmaNeural",
                "ar-SA-ZariyahNeural",
                "ar-SA-HamedNeural",
                "ar-AE-FatimaNeural",
            ],
        },
        "transcribe": {
            "serverUrl": os.environ.get("VOICE_TRANSCRIBE_URL", "/api/transcribe"),
            "serverEnabled": os.environ.get("VOICE_TRANSCRIBE_SERVER_ENABLED", "1") != "0",
            "openaiUrl": os.environ.get("OPENAI_TRANSCRIBE_URL", "https://api.openai.com/v1/audio/transcriptions"),
            "openaiModel": os.environ.get("VOICE_TRANSCRIBE_MODEL", "whisper-1"),
        },
        "diagnosticsEnabled": os.environ.get("VOICE_DIAGNOSTICS", "1") != "0",
    }
