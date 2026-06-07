from voice.utils.config import get_voice_config


def build_voice_diagnostics():
    return {
        "speechSynthesisSupported": False,
        "voicesLoadedCount": 0,
        "arabicVoicesFoundCount": 0,
        "selectedTtsMode": "text-only",
        "selectedVoiceName": "",
        "selectedVoiceLang": "",
        "getUserMediaGranted": False,
        "speechRecognitionAvailable": False,
        "mediaRecorderAvailable": False,
        "currentInputMode": "idle",
        "lastTranscriptionResult": "",
        "lastMicError": "",
        "lastTtsError": "",
    }


def get_runtime_voice_config():
    config = get_voice_config()
    config["diagnostics"] = build_voice_diagnostics()
    return config
