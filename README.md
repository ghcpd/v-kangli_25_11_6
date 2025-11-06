# Task Loop - Real-time Collaborative Document Editor

A modern web application for real-time collaborative document editing with WebSocket support, version history, conflict detection, and persistent storage.

## 🎯 Features

### Core Functionality
- **Real-time Collaboration**: Multiple users can edit the same document simultaneously using WebSockets
- **Multi-Document Support**: Create and manage multiple documents, each with independent editing sessions
- **User Presence**: See who's currently editing each document in real-time
- **Concurrency Handling**: Last Write Wins (LWW) strategy for conflict resolution
- **Client-side Debounce**: 400ms debounce mechanism to optimize network traffic

### Persistence & History
- **Document Versioning**: Automatic version tracking with the last 10 versions per document
- **JSONL Edit Logging**: Append-only edit logs for complete audit trail
- **Reconstruction**: Automatic document state reconstruction from edit logs on startup
- **Version History UI**: Browse and view document version history

### Conflict Handling
- **Conflict Detection**: Automatically detects overlapping edits within a time window
- **Visual Feedback**: Red highlighting for conflicted lines in the editor
- **Conflict Logging**: Console warnings and event emissions for conflict awareness

### Authentication & Security
- **User Registration & Login**: Flask-Login based authentication
- **Session Management**: Cookie-based session persistence
- **Access Control**: Document ownership and access verification

## 📋 Project Structure

```
task-loop/
├── app/
│   ├── __init__.py           # Flask app factory
│   ├── models.py             # SQLAlchemy models
│   ├── routes.py             # HTTP route handlers
│   ├── events.py             # WebSocket event handlers
│   ├── templates/            # Jinja2 templates
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   └── editor.html
│   └── static/               # Frontend assets
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── editor.js
├── config/
│   └── config.py             # Configuration settings
├── tests/
│   ├── conftest.py           # Pytest fixtures
│   ├── test_auth.py          # Authentication tests
│   ├── test_documents.py     # Document management tests
│   ├── test_collaboration.py # Collaboration tests
│   └── test_multi_document.py # Multi-document tests
├── data/                     # JSONL edit logs (created at runtime)
├── requirements.txt          # Python dependencies
├── run.py                    # Application entry point
├── setup.sh / setup.bat      # Setup scripts
├── run_tests.sh / run_tests.bat # Test runners
├── Dockerfile                # Docker configuration
├── docker-compose.yml        # Docker Compose setup
└── README.md                 # This file
```

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- pip and venv
- (Optional) Docker and Docker Compose

### Local Setup

#### On Linux/macOS:
```bash
# Clone repository
git clone <repository-url>
cd task-loop

# Run setup script
chmod +x setup.sh
./setup.sh

# Activate virtual environment
source venv/bin/activate

# Start the application
python run.py
```

#### On Windows:
```cmd
# Clone repository
git clone <repository-url>
cd task-loop

# Run setup script
setup.bat

# Activate virtual environment (if not automatic)
venv\Scripts\activate.bat

# Start the application
python run.py
```

The application will be available at `http://localhost:5000`

### Docker Setup

```bash
# Build and run with Docker Compose
docker-compose up

# Or build manually
docker build -t task-loop .
docker run -p 5000:5000 -v $(pwd)/data:/app/data task-loop
```

## 📖 Usage

### Creating a Document
1. Log in with your account
2. Click "+ Create New Document"
3. Enter a title (auto-generates unique slug)
4. Start editing!

### Real-time Editing
- Type to edit; changes sync to all connected users in real-time
- Client-side debounce (400ms) batches updates for efficiency
- Press Ctrl+S (or Cmd+S) to manually flush edits
- Edits automatically flush after 400ms of inactivity

### Viewing History
- Click "📋 History" button in the editor
- View the last 10 versions with:
  - Version number
  - Editor username
  - Timestamp
  - Change summary

### Conflict Resolution
- Conflicts detected when multiple users edit within 2-second window
- ⚠️ Warning displayed with conflicting users' names
- Red border on editor highlights conflict
- Warning auto-dismisses after 5 seconds

### User Presence
- "👥 Users editing" counter shows active editors
- Updates in real-time as users join/leave

## 🧪 Testing

### Run All Tests
```bash
# Using setup scripts
./run_tests.sh          # Linux/macOS
run_tests.bat           # Windows

# Or manually
pytest tests/ -v --cov=app --cov-report=html
```

### Test Coverage
The test suite includes:
- **Authentication**: Registration, login, logout, protected routes
- **Document Management**: Creation, retrieval, history
- **Real-time Collaboration**: JSONL logging, version creation, edit tracking
- **Conflict Detection**: Conflict tracking and resolution
- **Multi-document**: Document isolation, separate edit logs, user presence per doc

### Test Reports
- Terminal output shows test results
- HTML coverage report generated in `htmlcov/index.html`

## 🏗️ Architecture

### Backend (Flask + SQLAlchemy)

**Models**:
- `User`: Authentication and document ownership
- `Document`: Document metadata and content
- `DocumentVersion`: Version history tracking (max 10 per doc)
- `EditLog`: Audit trail of all edits

**Real-time Events (WebSocket)**:
- `join_document`: User joins editing session
- `leave_document`: User leaves editing session
- `edit_document`: Real-time edit with debounce
- `flush_edit`: Persist edit to database
- `user_presence_update`: Broadcast user count
- `content_update`: Broadcast content changes
- `conflict_detected`: Alert on concurrent edits
- `edit_flushed`: Confirm edit persistence

**Persistence**:
- SQLite database for metadata and versions
- JSONL files (`data/document_*_edits.jsonl`) for append-only edit log
- Last Write Wins (LWW) for conflict resolution

### Frontend (HTML5 + JavaScript)

**Features**:
- Real-time textarea synchronization via WebSocket
- 400ms client-side debounce for network optimization
- Conflict highlighting with visual feedback
- History panel for version browsing
- Responsive design with CSS Grid/Flexbox

**Key Functions**:
- `initializeEditor()`: Setup WebSocket and editor
- `setupSocketEvents()`: Handle real-time updates
- `setupEditorEvents()`: Debounce and send edits
- `showConflictWarning()`: Visual conflict feedback
- `loadHistory()`: Fetch and display version history

## 📊 Data Format

### JSONL Edit Log
Each line in `data/document_*_edits.jsonl`:
```json
{
  "user_id": 1,
  "content": "Full document content at this point",
  "timestamp": "2025-11-06T10:30:45.123456"
}
```

### Database Schema
- **users**: id, username, email, password_hash, created_at
- **documents**: id, title, slug, content, owner_id, created_at, updated_at
- **document_versions**: id, document_id, version_number, content, editor_id, diff_summary, created_at
- **edit_logs**: id, document_id, editor_id, content, timestamp

## ⚙️ Configuration

Edit `config/config.py` to customize:
- `SECRET_KEY`: Session encryption (change in production)
- `SQLALCHEMY_DATABASE_URI`: Database URL
- `PERMANENT_SESSION_LIFETIME`: Session duration
- `SESSION_COOKIE_SECURE`: HTTPS-only cookies

### Environment Variables
```bash
export SECRET_KEY="your-secret-key"
export DATABASE_URL="postgresql://user:pass@localhost/taskloop"
export FLASK_ENV="production"
```

## 🔒 Security Considerations

### Current Implementation
- Password hashing with Werkzeug
- Session-based authentication with Flask-Login
- CSRF protection ready (implement `flask-wtf` for forms)
- CORS configured for WebSocket

### Production Recommendations
- [ ] Use HTTPS/WSS (secure WebSocket)
- [ ] Set `SESSION_COOKIE_SECURE=True`
- [ ] Use strong `SECRET_KEY`
- [ ] Implement rate limiting
- [ ] Add document sharing/permissions
- [ ] Audit logging for compliance
- [ ] SQL injection prevention (using ORM)

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Linux/macOS: Find and kill process on port 5000
lsof -ti:5000 | xargs kill -9

# Windows: Find process on port 5000
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### Database Errors
```bash
# Reset database
rm task_loop.db
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
```

### WebSocket Connection Issues
- Check browser console for errors (F12)
- Verify server is running on `http://localhost:5000`
- Check firewall/proxy settings
- Ensure `flask-socketio` version compatibility

## 📝 Development

### Adding New Features
1. Create model in `app/models.py`
2. Add database migration if needed
3. Implement routes in `app/routes.py`
4. Add WebSocket handlers in `app/events.py`
5. Update frontend templates and JavaScript
6. Add tests in `tests/test_*.py`

### Code Style
```bash
# Check code quality
pip install flake8
flake8 app tests
```

### Git Workflow
```bash
git add .
git commit -m "feat: add new feature"
git push origin main
```

## 📄 License

This project is open-source and available under the MIT License.

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Submit a pull request

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review test files for usage examples

## 🎓 Learning Resources

- Flask Documentation: https://flask.palletsprojects.com/
- Flask-SocketIO: https://flask-socketio.readthedocs.io/
- SQLAlchemy ORM: https://docs.sqlalchemy.org/
- Socket.IO Client: https://socket.io/docs/client-api/
- WebSocket Protocol: https://tools.ietf.org/html/rfc6455

## 🗺️ Roadmap

- [ ] Document sharing and permissions
- [ ] Real-time cursor positions (awareness)
- [ ] Operational Transformation (OT) for better conflict resolution
- [ ] Rich text editing (Markdown support)
- [ ] Document templates
- [ ] Activity timeline/comments
- [ ] Export to PDF/Markdown
- [ ] Dark mode UI
- [ ] Mobile app
- [ ] Offline sync