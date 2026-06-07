import os

import requests
from flask import Blueprint, jsonify, request


transcribe_bp = Blueprint("transcribe_bp", __name__)


def _extract_text(payload):
    if isinstance(payload, dict):
        if payload.get("text"):
            return payload["text"]
        if payload.get("transcript"):
            return payload["transcript"]
        choices = payload.get("choices") or []
        if choices and isinstance(choices, list):
            first = choices[0] or {}
            if isinstance(first, dict):
                text = first.get("text")
                if text:
                    return text
    return ""


@transcribe_bp.route("/api/transcribe", methods=["POST"])
def transcribe():
    uploaded = request.files.get("audio")
    lang = (request.form.get("lang") or request.args.get("lang") or "en").strip().lower()

    if not uploaded:
        return jsonify({"ok": False, "message": "audio file is required"}), 400

    custom_url = os.environ.get("VOICE_TRANSCRIBE_URL", "").strip()
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    openai_url = os.environ.get("OPENAI_TRANSCRIBE_URL", "https://api.openai.com/v1/audio/transcriptions").strip()
    model = os.environ.get("VOICE_TRANSCRIBE_MODEL", "whisper-1").strip()

    target_url = custom_url or openai_url
    if not target_url:
        return jsonify({"ok": False, "message": "No transcription backend configured", "lang": lang}), 503

    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    files = {"file": (uploaded.filename or "audio.webm", uploaded.stream, uploaded.mimetype or "application/octet-stream")}
    data = {"model": model, "language": lang, "response_format": "json"}

    try:
        response = requests.post(target_url, headers=headers, files=files, data=data, timeout=60)
        response.raise_for_status()
        payload = response.json()
        transcript = _extract_text(payload)
        if not transcript:
            transcript = response.text.strip()
        return jsonify({"ok": True, "text": transcript, "raw": payload})
    except requests.RequestException as exc:
        return jsonify({"ok": False, "message": str(exc), "lang": lang}), 500
    except ValueError:
        return jsonify({"ok": False, "message": "Invalid JSON from transcription backend", "lang": lang}), 500
