# K2 Think V2 | Conversational IPIP-50 Big Five Demo

Standalone Flask demo for a K2 Think V2-led educational Big Five assessment.

The visible experience is a natural conversation. Hidden logic keeps deterministic evidence tracking, confidence estimates, adaptive question selection, partial reports, student guidance, and educator summaries.

## Features

- K2-led open-ended conversational flow.
- Deterministic hidden scoring and evidence tracking.
- Adaptive question reduction based on confidence and coverage.
- Clarify, example, and clickable options when requested.
- "End test now" partial report generation.
- Arabic and English UI support.
- Browser voice support with server Arabic TTS fallback.
- K2 connectivity test at `/api/k2/test`.
- Deployment health checks at `/health` and `/api/health`.

## Local Windows Run

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
waitress-serve --listen=0.0.0.0:5000 app:app
```

Open:

```text
http://127.0.0.1:5000/
```

You can also use the helper script:

```powershell
.\run_local.ps1
```

or:

```bat
run_local.bat
```

`gunicorn app:app` is for Linux/Render only. Native Windows uses Waitress because Gunicorn depends on Unix-only modules such as `fcntl`.

For quick development, `python app.py` still works locally:

```powershell
python app.py
```

## Smoke Test

```powershell
.\.venv\Scripts\python.exe smoke_test.py
```

## Required Environment Variables

Set these in Render and in local `.env` when needed:

```env
FLASK_SECRET=replace-with-a-long-random-secret
K2_API_KEY=your-k2-api-key
K2_API_URL=https://api.k2think.ai/v1/chat/completions
K2_MODEL=MBZUAI-IFM/K2-Think-v2
```

Recommended production variables:

```env
FLASK_DEBUG=0
SESSION_COOKIE_SECURE=1
SESSION_COOKIE_SAMESITE=Lax
VOICE_DIAGNOSTICS=0
VOICE_TTS_SERVER_ENABLED=1
VOICE_TRANSCRIBE_SERVER_ENABLED=1
K2_TEST_DEBUG=0
```

Optional voice/transcription variables:

```env
VOICE_ENGLISH_SERVER_VOICE=en-US-JennyNeural
VOICE_TRANSCRIBE_URL=
VOICE_TRANSCRIBE_MODEL=whisper-1
OPENAI_API_KEY=
OPENAI_TRANSCRIBE_URL=https://api.openai.com/v1/audio/transcriptions
```

Do not commit `.env`. It is ignored by `.gitignore`.

## Render Deployment

Primary target: Render Web Service.

### Exact Render/Linux Commands

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
gunicorn app:app
```

Health check path:

```text
/health
```

### Render Steps

1. Push this project to a GitHub repository.
2. In Render, create a new **Web Service**.
3. Connect the GitHub repository.
4. Choose Python environment.
5. Set build command to `pip install -r requirements.txt`.
6. Set start command to `gunicorn app:app`.
7. Set health check path to `/health`.
8. Add environment variables:
   - `FLASK_SECRET=replace-with-a-long-random-secret`
   - `K2_API_KEY=your-k2-api-key`
   - `K2_API_URL=https://api.k2think.ai/v1/chat/completions`
   - `K2_MODEL=MBZUAI-IFM/K2-Think-v2`
   - `FLASK_DEBUG=0`
   - `SESSION_COOKIE_SECURE=1`
   - `SESSION_COOKIE_SAMESITE=Lax`
   - `VOICE_DIAGNOSTICS=0`
   - `VOICE_TTS_SERVER_ENABLED=1`
   - `VOICE_TRANSCRIBE_SERVER_ENABLED=1`
   - `K2_TEST_DEBUG=0`
9. Deploy.
10. Open `/health` on the Render URL to confirm the service is up.
11. Use the generated Render URL as the public competition demo link.

The demo link will look like:

```text
https://your-render-service-name.onrender.com/
```

This repository also includes `render.yaml`, so Render can detect the same build/start/health configuration if you use Blueprint deployment.

## K2 Test Route Safety

`/api/k2/test` checks whether the configured K2 endpoint responds. It does not return the API key.

By default it returns a compact response:

```json
{
  "ok": true,
  "status_code": 200,
  "message": "K2 API request completed.",
  "answer_text": "...",
  "details": {
    "configured": true,
    "model": "MBZUAI-IFM/K2-Think-v2",
    "url": "https://api.k2think.ai/v1/chat/completions"
  }
}
```

Set `K2_TEST_DEBUG=1` only during development if you need raw K2 response fields.

## Voice Behavior In Deployment

- Browser voice features require HTTPS and browser permission.
- Render provides HTTPS on the generated `.onrender.com` URL.
- If browser speech synthesis is unavailable, the UI degrades gracefully.
- Arabic server TTS uses temporary files only during request processing and does not require persistent local storage.
- Generated reports may be written under `data/responses`; on free hosting this storage should be treated as ephemeral.

## Temporary Local Public Link

Render is the recommended competition demo path.

If you need a temporary link before deployment, run the app locally on port 5000:

```powershell
.\.venv\Scripts\activate
waitress-serve --listen=0.0.0.0:5000 app:app
```

Then expose `http://127.0.0.1:5000` with a tunnel tool. Use the tunnel's HTTPS URL as a temporary demo link.

ngrok example:

```powershell
ngrok http 5000
```

Cloudflare Tunnel example:

```powershell
cloudflared tunnel --url http://127.0.0.1:5000
```

The tunnel URL will look like:

```text
https://temporary-name.ngrok-free.app/
```

or:

```text
https://temporary-name.trycloudflare.com/
```

## Project Notes

- Flask app object: `app` in `app.py`.
- Local Windows entry point: `waitress-serve --listen=0.0.0.0:5000 app:app`.
- Production Linux/Render entry point: `gunicorn app:app`.
- Static files are served by Flask from `static/`.
- Templates are served from `templates/`.
- K2 integration lives in `k2think/k2_adapter.py`.
- Conversation state and deterministic evidence logic live in `k2think/engine.py`.
- Voice routes live under `voice/routes/`.
