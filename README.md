# Task Loop

This repository contains a minimal real-time collaborative editor demo (Task Loop).

Quick start (Windows PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Run tests (PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
```

Files added:
- `app.py` - Flask app with Flask-SocketIO and persistence
- `templates/` - HTML templates
- `static/app.js` - client JS with debounce and conflict highlights
- `data/document_edits.jsonl` - append-only edit log
- `requirements.txt`, `Dockerfile`, `run_test.sh`, `tests/`
