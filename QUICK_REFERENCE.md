# Task Loop - Quick Reference Guide

## 🚀 Quick Start

### Setup (Linux/macOS)
```bash
chmod +x setup.sh && ./setup.sh
source venv/bin/activate
python run.py
```

### Setup (Windows)
```cmd
setup.bat
python run.py
```

**URL**: http://localhost:5000

---

## 👤 Demo Credentials
```
alice / password123
bob / password123
charlie / password123
```

**Initialize Demo Data**:
```bash
./init_demo_data.sh      # Linux/macOS
init_demo_data.bat       # Windows
```

---

## 🧪 Testing

```bash
# All tests
./run_tests.sh           # Linux/macOS
run_tests.bat            # Windows

# Specific test
pytest tests/test_auth.py -v

# With coverage
pytest tests/ --cov=app --cov-report=html
```

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `run.py` | Application entry point |
| `app/__init__.py` | Flask factory |
| `app/models.py` | Database models |
| `app/routes.py` | HTTP endpoints |
| `app/events.py` | WebSocket handlers |
| `app/templates/editor.html` | Main editor UI |
| `app/static/js/editor.js` | Client logic |
| `config/config.py` | Configuration |

---

## 🏗️ Project Structure

```
app/                    # Backend application
  models.py            # SQLAlchemy models
  routes.py            # HTTP routes
  events.py            # WebSocket handlers
  templates/           # HTML templates (5 files)
  static/              # CSS/JavaScript
config/                # Configuration
tests/                 # Test suite (24 tests)
data/                  # JSONL edit logs
requirements.txt       # Dependencies
run.py                 # Server entry point
Dockerfile             # Container config
docker-compose.yml     # Docker Compose setup
```

---

## 🔌 Key Features

| Feature | Implementation |
|---------|-----------------|
| **Real-time Sync** | WebSocket (Socket.IO) |
| **Conflict Resolution** | Last Write Wins (LWW) |
| **Debounce** | 400ms client-side |
| **Persistence** | SQLite + JSONL |
| **Versioning** | Last 10 versions stored |
| **Conflict Detection** | 2-second time window |
| **Authentication** | Flask-Login + Password hashing |
| **Testing** | Pytest with 24 tests |

---

## 🔧 Configuration

### Environment Variables (`.env`)
```bash
FLASK_ENV=development
SECRET_KEY=dev-key-change-in-production
DATABASE_URL=sqlite:///task_loop.db
DEBUG=True
```

### Server Settings (`config/config.py`)
- `SECRET_KEY`: Session encryption
- `SQLALCHEMY_DATABASE_URI`: Database URL
- `PERMANENT_SESSION_LIFETIME`: Session timeout
- `SESSION_COOKIE_SECURE`: HTTPS only (production)

---

## 📊 Database Models

```
User
├── id
├── username (unique)
├── email (unique)
├── password_hash
└── created_at

Document
├── id
├── title
├── slug (unique)
├── content
├── owner_id (FK: User)
├── created_at
└── updated_at

DocumentVersion
├── id
├── document_id (FK: Document)
├── version_number
├── content
├── editor_id (FK: User)
├── diff_summary
└── created_at

EditLog
├── id
├── document_id (FK: Document)
├── editor_id (FK: User)
├── content
└── timestamp
```

---

## 🌐 API Endpoints

### Authentication
- `POST /register` - User signup
- `POST /login` - User login
- `GET /logout` - User logout

### Documents
- `GET /` - Dashboard
- `POST /document/create` - Create document
- `GET /document/<slug>` - Open editor
- `GET /api/document/<id>/history` - Version history
- `GET /api/document/<id>/content` - Get content

---

## 📡 WebSocket Events

### Client → Server
- `join_document` - Join editing session
- `leave_document` - Leave session
- `edit_document` - Send edit (no persist)
- `flush_edit` - Persist edit

### Server → Client
- `user_presence_update` - Active users
- `content_update` - Real-time sync
- `edit_flushed` - Edit confirmed
- `conflict_detected` - Conflict alert
- `error` - Error message

---

## 🐳 Docker

### Build
```bash
docker build -t task-loop .
```

### Run
```bash
docker run -p 5000:5000 -v $(pwd)/data:/app/data task-loop
```

### With Docker Compose
```bash
docker-compose up
```

---

## 🔒 Security Checklist

- ✅ Password hashing (Werkzeug)
- ✅ Session management (Flask-Login)
- ✅ CSRF protection (Flask-WTF ready)
- ✅ SQL injection prevention (ORM)
- ⚠️ HTTPS (configure in production)
- ⚠️ WSS (WebSocket Secure in production)
- ⚠️ Rate limiting (implement if needed)
- ⚠️ Authorization (ready for document sharing)

---

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Linux/macOS
lsof -ti:5000 | xargs kill -9

# Windows
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### Database Issues
```bash
# Reset database
rm task_loop.db
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
```

### WebSocket Not Connecting
1. Check browser console (F12)
2. Verify server running
3. Check firewall settings
4. Ensure `python-socketio` installed

---

## 📚 Documentation

| Document | Content |
|----------|---------|
| `README.md` | Main documentation |
| `DEVELOPER_GUIDE.md` | Technical details |
| `COMPLETION_SUMMARY.md` | Project status |
| `TEST_REPORT_TEMPLATE.md` | Test reporting |

---

## 🚢 Deployment Steps

1. **Prepare Server**
   ```bash
   git clone <repo>
   cd task-loop
   ./setup.sh
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with production values
   ```

3. **Initialize Database**
   ```bash
   python run.py  # Creates database on first run
   ```

4. **Run with Gunicorn**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 run:app
   ```

5. **Setup Reverse Proxy** (Nginx/Apache for HTTPS)

---

## 📈 Performance Tips

1. **Database**: Use PostgreSQL for production
2. **Worker Processes**: Scale with Gunicorn workers
3. **Redis**: Use for WebSocket scalability
4. **Caching**: Implement for history queries
5. **Monitoring**: Setup APM tools

---

## 🎓 Learning Path

1. Start with `README.md` - Understand features
2. Review `DEVELOPER_GUIDE.md` - Learn architecture
3. Study `app/models.py` - Database structure
4. Explore `app/routes.py` - HTTP endpoints
5. Check `app/events.py` - WebSocket logic
6. Run tests in `tests/` - See usage examples

---

## 💡 Common Tasks

### Add New User via CLI
```python
from app import create_app, db
from app.models import User

app = create_app()
with app.app_context():
    user = User(username='newuser', email='new@example.com')
    user.set_password('password')
    db.session.add(user)
    db.session.commit()
```

### Clear All Data
```bash
rm task_loop.db
rm data/document_*_edits.jsonl
```

### View Recent Edits
```bash
cat data/document_1_edits.jsonl | tail -5
```

### Check Test Coverage
```bash
pytest tests/ --cov=app --cov-report=term-missing
```

---

## 🔗 Useful Links

- Flask: https://flask.palletsprojects.com/
- Flask-SocketIO: https://flask-socketio.readthedocs.io/
- SQLAlchemy: https://docs.sqlalchemy.org/
- Socket.IO: https://socket.io/
- Pytest: https://docs.pytest.org/

---

## 📞 Getting Help

- **Issues**: Check GitHub issues
- **Documentation**: See README and DEVELOPER_GUIDE
- **Tests**: Review test files for examples
- **Comments**: Check code inline documentation

---

**Last Updated**: November 6, 2025  
**Version**: 1.0.0  
**Status**: Production Ready ✅
