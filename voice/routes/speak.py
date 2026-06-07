from urllib.parse import quote

from flask import Blueprint, Response, jsonify, request

from voice.providers.tts_provider import synthesize_tts_bytes


speak_bp = Blueprint("speak_bp", __name__)


@speak_bp.route("/api/speak", methods=["POST"])
def speak():
    payload = request.get_json(silent=True) or request.form or {}
    text = (payload.get("text") or "").strip()
    lang = (payload.get("lang") or "en").strip().lower()
    voice = (payload.get("voice") or "").strip() or None

    if not text:
        return jsonify({"ok": False, "message": "text is required"}), 400

    try:
        audio_bytes, selected_voice, cleaned_text = synthesize_tts_bytes(text, lang=lang, preferred_voice=voice)
        response = Response(audio_bytes, mimetype="audio/mpeg")
        response.headers["X-Selected-Voice"] = selected_voice
        response.headers["X-Cleaned-Text"] = quote(cleaned_text[:200], safe="")
        response.headers["X-TTS-Mode"] = "server"
        return response
    except Exception as exc:
        return jsonify({"ok": False, "message": str(exc), "mode": "server"}), 500
