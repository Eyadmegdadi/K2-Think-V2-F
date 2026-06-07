@echo off
if not exist ".venv\Scripts\activate.bat" (
  python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install -r requirements.txt
waitress-serve --listen=0.0.0.0:5000 app:app
