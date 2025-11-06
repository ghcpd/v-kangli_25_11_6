Task Loop - Collaborative Editor

This project demonstrates a simple real-time collaborative editor with server-side persistence and conflict visualization.

Quickstart (PowerShell):
1. Create a virtualenv and install dependencies:
   python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
2. Run the server:
   python app.py
3. Open http://localhost:5000 and register a new user, create a doc and invite others to edit.

Testing:
- Run in PowerShell: python -m pytest
- There is a run_test.ps1 script for convenience.

Files:
- app.py: Flask app with Flask-SocketIO, login, persistence to JSONL, conflict detection.
- static/editor.js: client code with 400ms debounce, presence update, conflict handling.
- tests/test_collab.py: Pytest tests for real-time updates, conflict detection and persistence.
- data/document_edits.jsonl: append-only log of each edit.

Notes on design:
- Last-write-wins strategy implemented on server; incoming edit becomes authoritative.
- Conflict detection checks line indices and timestamps with a 2s window; emits a SocketIO 'conflict' event when detected.
- History retains last 10 edits per document.

Test report template: tests/report.md
