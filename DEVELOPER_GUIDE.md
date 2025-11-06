# Task Loop - Developer Documentation

## Overview

Task Loop is a real-time collaborative document editing application built with Flask, SQLAlchemy, and WebSockets. This guide provides comprehensive information for developers contributing to the project.

## Table of Contents
1. [Architecture](#architecture)
2. [Development Setup](#development-setup)
3. [API Reference](#api-reference)
4. [WebSocket Events](#websocket-events)
5. [Database Schema](#database-schema)
6. [Testing Guide](#testing-guide)
7. [Deployment Guide](#deployment-guide)

## Architecture

### System Design

```
┌─────────────────┐
│   Clients       │
│  (WebSocket)    │
└────────┬────────┘
         │
    ┌────▼─────┐
    │   Flask   │
    │   Server  │
    └────┬──────┘
         │
    ┌────▼──────────┐
    │  SQLAlchemy   │
    │   + SQLite    │
    └───────────────┘
    
    ┌──────────────────┐
    │  JSONL Logs      │
    │  (data/*)        │
    └──────────────────┘
```

### Key Components

**Flask Application** (`app/__init__.py`)
- Factory pattern initialization
- Extension setup (SQLAlchemy, LoginManager, SocketIO)
- Blueprint registration
- Database initialization

**Models** (`app/models.py`)
- User: Authentication and ownership
- Document: Main content container
- DocumentVersion: History tracking
- EditLog: Audit trail

**Routes** (`app/routes.py`)
- HTTP endpoints for auth, documents, API
- RESTful endpoints for history and content
- Request validation and error handling

**Events** (`app/events.py`)
- WebSocket event handlers
- Real-time synchronization
- Conflict detection and resolution
- User presence tracking

### Concurrency Model

**Last Write Wins (LWW)**
- Server accepts latest received update
- Timestamp determines precedence
- Simple but may lose data in concurrent edits
- Suitable for simple collaborative scenarios

**Conflict Detection**
- Tracks edits within 2-second window
- Detects when multiple users edit
- Emits warning events to clients
- Does not prevent writes (LWW still applies)

## Development Setup

### Prerequisites
```bash
Python 3.9+
Git
Virtual environment support
SQLite3
```

### Initial Setup

```bash
# Clone repository
git clone <repo-url>
cd task-loop

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
pip install -e .  # Install in development mode

# Create .env file
cp .env.example .env

# Initialize database
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"

# Start development server
python run.py
```

### IDE Setup

**VS Code**
```json
{
  "python.linting.pylintEnabled": true,
  "python.linting.pylintArgs": ["--disable=all", "--enable=E,F"],
  "python.formatting.provider": "autopep8"
}
```

**PyCharm**
- Set project interpreter to virtual environment
- Enable Flask support
- Configure debugger for WebSocket support

## API Reference

### Authentication Endpoints

#### POST /register
Register new user.

**Request**
```
POST /register
Content-Type: application/x-www-form-urlencoded

username=alice&email=alice@example.com&password=secret&confirm_password=secret
```

**Response** (302 redirect)
```
Location: /login
Set-Cookie: session=...
```

**Error Cases**
- Missing fields: 422 (flash error)
- Username exists: 422 (flash error)
- Password mismatch: 422 (flash error)

#### POST /login
Authenticate user.

**Request**
```
POST /login
Content-Type: application/x-www-form-urlencoded

username=alice&password=secret
```

**Response** (302 redirect)
```
Location: /
Set-Cookie: session=...
```

**Error Cases**
- Invalid credentials: 422 (flash error)
- User not found: 422 (flash error)

#### GET /logout
Logout current user.

**Response** (302 redirect)
```
Location: /login
```

### Document Endpoints

#### GET /
Dashboard - list user's documents.

**Auth**: Required (Flask-Login)

**Response** (200)
```html
<!-- HTML page with document list -->
```

**Error Cases**
- Not authenticated: 302 redirect to /login

#### POST /document/create
Create new document.

**Auth**: Required

**Request**
```
POST /document/create
Content-Type: application/json

{
  "title": "My Document"
}
```

**Response** (200)
```json
{
  "id": 1,
  "slug": "my-document",
  "title": "My Document"
}
```

**Error Cases**
- Not authenticated: 401
- Missing title: 400

#### GET /document/<slug>
Open document editor.

**Auth**: Required

**Response** (200)
```html
<!-- Editor interface with content loaded -->
```

**Error Cases**
- Document not found: 404
- Not authenticated: 302 redirect
- Not owner: 403 (if access control added)

#### GET /api/document/<doc_id>/history
Retrieve document version history.

**Auth**: Required

**Response** (200)
```json
{
  "versions": [
    {
      "version_number": 5,
      "editor": "alice",
      "timestamp": "2025-11-06T10:30:45",
      "diff_summary": "Added 50 chars"
    },
    ...
  ]
}
```

**Limitations**
- Returns only last 10 versions
- Only document owner can access

#### GET /api/document/<doc_id>/content
Get current document content.

**Auth**: Required

**Response** (200)
```json
{
  "content": "Full document text..."
}
```

## WebSocket Events

### Client → Server

#### join_document
Client joins a document editing session.

```javascript
socket.emit('join_document', {
  doc_id: 1
});
```

**Server Response**
```javascript
// Broadcasts to room:
socket.on('user_presence_update', {
  doc_id: 1,
  user_count: 3,
  users: ['alice', 'bob', 'charlie']
});
```

#### leave_document
Client leaves a document editing session.

```javascript
socket.emit('leave_document', {
  doc_id: 1
});
```

#### edit_document
Client sends real-time edit (with debounce).

```javascript
socket.emit('edit_document', {
  doc_id: 1,
  content: "Updated text...",
  cursor_pos: 42
});
```

**Behavior**
- No immediate persistence
- Broadcast to other users in real-time
- Updates are debounced (400ms) before flush

#### flush_edit
Client confirms edit for persistence.

```javascript
socket.emit('flush_edit', {
  doc_id: 1
});
```

**Server Actions**
1. Gets pending edit for document
2. Updates document.content
3. Creates DocumentVersion record
4. Appends to JSONL log
5. Detects conflicts
6. Emits 'edit_flushed' event
7. Emits 'conflict_detected' if applicable

### Server → Client

#### connected
Confirms client connection.

```javascript
socket.on('connected', {
  data: "alice connected"
});
```

#### user_presence_update
Notifies about active user count.

```javascript
socket.on('user_presence_update', {
  doc_id: 1,
  user_count: 2,
  users: ['alice', 'bob']
});
```

**Timing**: Emitted when user joins/leaves

#### content_update
Broadcasts real-time content changes.

```javascript
socket.on('content_update', {
  doc_id: 1,
  content: "Updated text...",
  user: "alice",
  cursor_pos: 50
});
```

**Timing**: Sent to other users during typing

#### edit_flushed
Confirms edit has been persisted.

```javascript
socket.on('edit_flushed', {
  doc_id: 1,
  content: "Persisted content...",
  user: "alice",
  version: 42
});
```

**Timing**: After server processes flush_edit

#### conflict_detected
Alerts about concurrent edits.

```javascript
socket.on('conflict_detected', {
  doc_id: 1,
  conflicts: [
    {
      user: "bob",
      timestamp: "2025-11-06T10:30:45"
    }
  ],
  message: "Conflict detected with 1 other edit(s)"
});
```

**Timing**: When flush_edit detects overlap

#### error
Notifies about event errors.

```javascript
socket.on('error', {
  message: "Document not found"
});
```

## Database Schema

### Users Table
```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username VARCHAR(80) UNIQUE NOT NULL,
  email VARCHAR(120) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
```

### Documents Table
```sql
CREATE TABLE documents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title VARCHAR(255) NOT NULL,
  slug VARCHAR(255) UNIQUE NOT NULL,
  content TEXT,
  owner_id INTEGER NOT NULL REFERENCES users(id),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_documents_slug ON documents(slug);
CREATE INDEX idx_documents_owner_id ON documents(owner_id);
```

### Document Versions Table
```sql
CREATE TABLE document_versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  document_id INTEGER NOT NULL REFERENCES documents(id),
  version_number INTEGER NOT NULL,
  content TEXT NOT NULL,
  editor_id INTEGER NOT NULL REFERENCES users(id),
  diff_summary VARCHAR(500),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(document_id, version_number)
);
CREATE INDEX idx_document_versions_doc_id ON document_versions(document_id);
```

### Edit Logs Table
```sql
CREATE TABLE edit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  document_id INTEGER NOT NULL REFERENCES documents(id),
  editor_id INTEGER NOT NULL REFERENCES users(id),
  content TEXT NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_edit_logs_doc_id ON edit_logs(document_id);
```

## Testing Guide

### Test Structure
```
tests/
├── conftest.py           # Pytest fixtures
├── test_auth.py          # Auth tests (7 cases)
├── test_documents.py     # Document tests (6 cases)
├── test_collaboration.py # Collab tests (7 cases)
└── test_multi_document.py # Multi-doc tests (4 cases)
```

### Running Tests

```bash
# All tests
pytest tests/ -v

# Specific file
pytest tests/test_auth.py -v

# Specific test
pytest tests/test_auth.py::TestAuthentication::test_login_user -v

# With coverage
pytest tests/ --cov=app --cov-report=html

# Watch mode
pytest-watch tests/
```

### Writing Tests

**Example Test**
```python
def test_create_document(client, sample_user):
    """Test document creation."""
    # 1. Authenticate
    client.post('/login', data={
        'username': 'testuser',
        'password': 'password123'
    })
    
    # 2. Perform action
    response = client.post('/document/create', json={
        'title': 'Test Document'
    })
    
    # 3. Assert results
    assert response.status_code == 200
    data = response.get_json()
    assert data['title'] == 'Test Document'
```

**Fixtures**
```python
@pytest.fixture
def client(app):
    """Test client for making requests."""
    return app.test_client()

@pytest.fixture
def sample_user(app):
    """Create test user."""
    with app.app_context():
        user = User(username='testuser', email='test@example.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        return user
```

## Deployment Guide

### Production Checklist

- [ ] Set `DEBUG = False` in config
- [ ] Generate strong `SECRET_KEY`
- [ ] Use PostgreSQL instead of SQLite
- [ ] Configure HTTPS/WSS
- [ ] Set `SESSION_COOKIE_SECURE = True`
- [ ] Enable CSRF protection
- [ ] Implement rate limiting
- [ ] Setup monitoring/logging
- [ ] Configure backup strategy
- [ ] Run security audit

### Docker Deployment

```bash
# Build image
docker build -t task-loop:1.0 .

# Run container
docker run -d \
  -p 5000:5000 \
  -v /data:/app/data \
  -e SECRET_KEY=<strong-key> \
  -e DATABASE_URL=postgresql://... \
  task-loop:1.0
```

### Systemd Service

```ini
[Unit]
Description=Task Loop
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/task-loop
Environment="PATH=/var/www/task-loop/venv/bin"
ExecStart=/var/www/task-loop/venv/bin/gunicorn run:app

[Install]
WantedBy=multi-user.target
```

## Contributing Guidelines

1. Fork repository
2. Create feature branch (`git checkout -b feature/xyz`)
3. Write tests for new functionality
4. Ensure tests pass (`pytest`)
5. Follow PEP 8 style guide
6. Commit with clear messages
7. Push to branch
8. Create Pull Request

---

**Last Updated**: November 6, 2025  
**Maintained By**: Development Team
