from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import json
import os

from k2think.engine import (
    append_assistant_message,
    bootstrap_session,
    get_chat_payload,
    get_result_payload,
    handle_user_input,
    is_complete,
    normalize_language,
    restore_state,
    save_state,
)
from k2think.labels import TRAIT_LABELS
from k2think.k2_adapter import test_connection
from voice.routes.speak import speak_bp
from voice.routes.transcribe import transcribe_bp
from voice.services.conversation_service import get_runtime_voice_config


def load_local_env():
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


load_local_env()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "dev-secret")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE=os.environ.get("SESSION_COOKIE_SAMESITE", "Lax"),
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1",
)
RESPONSES_DIR = os.path.join(os.path.dirname(__file__), "data", "responses")
os.makedirs(RESPONSES_DIR, exist_ok=True)
app.register_blueprint(speak_bp)
app.register_blueprint(transcribe_bp)


@app.context_processor
def inject_voice_config():
    return {"voice_config": get_runtime_voice_config(), "trait_labels": TRAIT_LABELS}


@app.route("/health")
@app.route("/api/health")
def health():
    return jsonify({"ok": True, "service": "k2-ipip-demo"})


@app.route("/")
def index():
    state = restore_state(session)
    lang = state["lang"] if state else "en"
    return render_template("index.html", state=state, lang=lang)


@app.route("/start", methods=["POST"])
def start():
    name = request.form.get("name", "").strip() or "Student"
    lang = normalize_language(request.form.get("lang", "en"))
    state = bootstrap_session(name=name, lang=lang)
    save_state(session, state)
    return redirect(url_for("chat"))


@app.route("/chat")
def chat():
    state = restore_state(session)
    if not state:
        return redirect(url_for("index"))
    if is_complete(state):
        return redirect(url_for("results"))
    payload = get_chat_payload(state)
    return render_template("chat.html", **payload)


@app.route("/chat/send", methods=["POST"])
def chat_send():
    state = restore_state(session)
    if not state:
        return redirect(url_for("index"))
    option_choice = request.form.get("option", "").strip()
    rating_choice = request.form.get("rating", "").strip()
    user_text = option_choice or rating_choice or request.form.get("message", "").strip()
    helper = request.form.get("helper", "").strip()
    next_state, assistant_message = handle_user_input(state, user_text=user_text, helper=helper)
    if assistant_message:
        append_assistant_message(next_state, assistant_message)
    save_state(session, next_state)
    if is_complete(next_state):
        return redirect(url_for("results"))
    return redirect(url_for("chat"))


@app.route("/reset")
def reset():
    session.clear()
    return redirect(url_for("index"))


@app.route("/results")
def results():
    state = restore_state(session)
    if not state:
        return redirect(url_for("index"))
    if not is_complete(state):
        return redirect(url_for("chat"))
    result_payload = get_result_payload(state)
    response_id = result_payload["response_id"]
    path = os.path.join(RESPONSES_DIR, f"{response_id}.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(result_payload, handle, ensure_ascii=False, indent=2)
    return render_template("results.html", **result_payload)


@app.route("/api/k2/test", methods=["POST"])
def api_k2_test():
    return test_connection()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
