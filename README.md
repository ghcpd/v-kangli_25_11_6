# Task Loop

A real-time collaborative document editing web application that allows multiple users to edit the same text simultaneously, with authentication, version control, conflict visualization, and persistent edit logging.

## Features

- **Real-time Collaboration**: Multiple users can edit the same document simultaneously using WebSockets (Flask-SocketIO)
- **User Authentication**: Registration and login using Flask-Login with session-based authentication
- **Document Management**: Create, view, and edit multiple documents
- **User Presence**: See how many users are currently editing each document
- **Version History**: Track the last 10 versions of each document with user, timestamp, and change summary
- **Conflict Detection**: Automatically detect and visualize conflicts when users edit the same or nearby lines
- **Persistence**: Documents and edit history are stored on disk and loaded on server restart
- **Edit Logging**: All edits are logged to a JSONL file for audit and recovery
- **Debounce Mechanism**: Client-side 400ms debounce to reduce network traffic

## Architecture

### Backend
- **Flask**: Web framework
- **Flask-SocketIO**: Real-time WebSocket communication
- **Flask-Login**: User authentication and session management
- **Last Write Wins (LWW)**: Simple conflict resolution strategy

### Frontend
- **Vanilla JavaScript**: No framework dependencies
- **Socket.IO Client**: Real-time communication
- **Debounce**: 400ms client-side debounce for efficient updates

### Data Storage
- **Documents**: Stored as text files in `data/documents/`
- **Edit History**: Append-only JSONL file at `data/document_edits.jsonl`
- **Users**: JSON file at `data/users.json`
- **Versions**: In-memory with last 10 versions per document

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup

#### Option 1: Using setup script (Linux/Mac)
```bash
chmod +x setup.sh
./setup.sh
source venv/bin/activate
python app.py
```

#### Option 2: Manual setup
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create data directories
mkdir -p data/documents

# Run the application
python app.py
```

#### Option 3: Using Docker
```bash
# Build the image
docker build -t task-loop .

# Run the container
docker run -p 5000:5000 task-loop
```

## Usage

1. **Start the server**:
   ```bash
   python app.py
   ```

2. **Access the application**:
   Open your browser and navigate to `http://localhost:5000`

3. **Register/Login**:
   - Create a new account or login with existing credentials

4. **Create a document**:
   - Click "Create New Document" on the dashboard

5. **Edit collaboratively**:
   - Open the same document in multiple browser tabs/windows
   - Start typing - changes appear in real-time for all users
   - View user presence count in the editor header

6. **View version history**:
   - Click "Version History" button in the editor
   - See the last 10 versions with user, timestamp, and summary

## Testing

### Run automated tests
```bash
# Using the test script
chmod +x run_test.sh
./run_test.sh

# Or directly with pytest
pytest tests/ -v
```

### Test coverage
```bash
pytest tests/ --cov=app --cov-report=html
```

### Manual testing checklist
See `tests/test_report_template.md` for a comprehensive testing checklist.

## Project Structure

```
task-loop/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── Dockerfile            # Docker configuration
├── setup.sh              # Setup script
├── run_test.sh           # Test runner script
├── README.md             # This file
├── templates/            # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── editor.html
├── static/               # Static files
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── dashboard.js
│       └── editor.js
├── tests/                # Test files
│   ├── __init__.py
│   ├── test_collaboration.py
│   ├── test_persistence.py
│   ├── test_conflicts.py
│   └── test_report_template.md
└── data/                 # Data directory (created at runtime)
    ├── documents/        # Document files
    ├── document_edits.jsonl  # Edit log
    └── users.json        # User data
```

## Configuration

### Environment Variables
- `SECRET_KEY`: Flask secret key (default: 'task-loop-secret-key-change-in-production')
- `PORT`: Server port (default: 5000)
- `HOST`: Server host (default: '0.0.0.0')

### Data Directories
- `DATA_DIR`: Base data directory (default: 'data')
- `DOCUMENTS_DIR`: Document storage (default: 'data/documents')
- `EDITS_LOG`: Edit log file (default: 'data/document_edits.jsonl')
- `USERS_FILE`: User data file (default: 'data/users.json')

## API Endpoints

### Web Routes
- `GET /` - Redirect to dashboard or login
- `GET /login` - Login page
- `POST /login` - Login form submission
- `GET /register` - Registration page
- `POST /register` - Registration form submission
- `GET /logout` - Logout
- `GET /dashboard` - User dashboard
- `GET /editor/<doc_id>` - Document editor

### API Routes
- `GET /api/documents` - List all documents
- `POST /api/documents` - Create new document
- `GET /api/documents/<doc_id>/versions` - Get version history

### SocketIO Events
- `connect` - Client connects
- `join_document` - Join a document room
- `leave_document` - Leave a document room
- `document_edit` - Send document edit
- `document_content` - Receive current document content
- `document_update` - Receive document update from other users
- `presence_update` - Receive user presence count update
- `conflict_detected` - Receive conflict detection event

## Conflict Resolution

The application uses a **Last Write Wins (LWW)** strategy:
- The server accepts the latest received update as authoritative
- When conflicts are detected (users editing same/nearby lines within 2 seconds), a conflict event is emitted
- Clients highlight conflicted areas and log warnings to console

## Security Considerations

⚠️ **Important**: This is a development/prototype application. For production use:

1. Change the `SECRET_KEY` in `app.py`
2. Use environment variables for sensitive configuration
3. Implement proper password strength requirements
4. Add rate limiting
5. Use HTTPS in production
6. Implement proper session security
7. Add input validation and sanitization
8. Consider using a production WSGI server (e.g., Gunicorn)

## Limitations

- Simple LWW conflict resolution (may lose edits)
- In-memory version storage (lost on server restart)
- No document deletion
- No user management UI
- Basic conflict visualization
- No document sharing/permissions

## Contributing

This is an open-source project. Contributions are welcome!

## License

[Specify your license here]

## Support

For issues and questions, please open an issue on the project repository.
