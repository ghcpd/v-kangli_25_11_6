# Quick Start Guide

## Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

## Quick Setup (5 minutes)

### Windows
1. Open Command Prompt or PowerShell
2. Run: `setup.bat`
3. Activate virtual environment: `venv\Scripts\activate`
4. Start server: `python app.py`
5. Open browser: `http://localhost:5000`

### Linux/Mac
1. Open Terminal
2. Run: `chmod +x setup.sh && ./setup.sh`
3. Activate virtual environment: `source venv/bin/activate`
4. Start server: `python app.py`
5. Open browser: `http://localhost:5000`

### Docker
1. Build: `docker build -t task-loop .`
2. Run: `docker run -p 5000:5000 task-loop`
3. Open browser: `http://localhost:5000`

## First Steps

1. **Register a new account**
   - Click "Register here" on the login page
   - Enter username and password
   - You'll be automatically logged in

2. **Create a document**
   - Click "Create New Document" on the dashboard
   - You'll be redirected to the editor

3. **Test real-time collaboration**
   - Open the same document URL in another browser tab/window
   - Register/login as a different user
   - Start typing in one tab - see changes appear in the other tab in real-time!

4. **View version history**
   - Click "Version History" button in the editor
   - See all previous versions with user, timestamp, and summary

## Testing

### Run automated tests
- Windows: `run_test.bat`
- Linux/Mac: `./run_test.sh`
- Or: `pytest tests/ -v`

## Troubleshooting

### Port already in use
If port 5000 is already in use, modify `app.py`:
```python
socketio.run(app, debug=True, host='0.0.0.0', port=5001)  # Change port
```

### Module not found errors
Make sure you've activated the virtual environment:
- Windows: `venv\Scripts\activate`
- Linux/Mac: `source venv/bin/activate`

### WebSocket connection issues
- Make sure the server is running
- Check browser console for errors
- Ensure you're logged in before connecting

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check [tests/test_report_template.md](tests/test_report_template.md) for testing guidelines
- Explore the codebase to understand the architecture

