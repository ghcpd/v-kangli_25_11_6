from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os
import time
from datetime import datetime, timezone
from collections import defaultdict
import difflib

app = Flask(__name__)
app.config['SECRET_KEY'] = 'task-loop-secret-key-change-in-production'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Data directories
DATA_DIR = 'data'
DOCUMENTS_DIR = os.path.join(DATA_DIR, 'documents')
EDITS_LOG = os.path.join(DATA_DIR, 'document_edits.jsonl')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(DOCUMENTS_DIR, exist_ok=True)

# In-memory storage
users = {}
documents = {}  # document_id -> content
document_versions = defaultdict(list)  # document_id -> list of versions
user_presence = defaultdict(set)  # document_id -> set of user_ids
recent_edits = defaultdict(list)  # document_id -> list of (user_id, line_index, timestamp)

# User class for Flask-Login
class User(UserMixin):
    def __init__(self, user_id, username, password_hash):
        self.id = user_id
        self.username = username
        self.password_hash = password_hash

@login_manager.user_loader
def load_user(user_id):
    return users.get(user_id)

def load_users():
    """Load users from disk"""
    global users
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            data = json.load(f)
            users = {uid: User(uid, data[uid]['username'], data[uid]['password_hash']) 
                    for uid in data}

def save_users():
    """Save users to disk"""
    data = {uid: {'username': users[uid].username, 'password_hash': users[uid].password_hash}
            for uid in users}
    with open(USERS_FILE, 'w') as f:
        json.dump(data, f)

def load_documents():
    """Load documents and edit history from JSONL"""
    global documents, document_versions
    
    if not os.path.exists(EDITS_LOG):
        return
    
    with open(EDITS_LOG, 'r') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                edit = json.loads(line)
                doc_id = edit.get('document_id')
                if not doc_id:
                    continue
                
                # Reconstruct document content
                if doc_id not in documents:
                    documents[doc_id] = ""
                
                # Apply edit
                if edit.get('action') == 'update':
                    documents[doc_id] = edit.get('content', '')
                
                # Store version
                version = {
                    'user_id': edit.get('user_id'),
                    'username': edit.get('username'),
                    'timestamp': edit.get('timestamp'),
                    'summary': edit.get('summary', ''),
                    'content': edit.get('content', '')
                }
                document_versions[doc_id].append(version)
                
                # Keep only last 10 versions
                if len(document_versions[doc_id]) > 10:
                    document_versions[doc_id] = document_versions[doc_id][-10:]
                    
            except json.JSONDecodeError:
                continue

def save_document(doc_id, content):
    """Save document to disk"""
    doc_path = os.path.join(DOCUMENTS_DIR, f"{doc_id}.txt")
    with open(doc_path, 'w', encoding='utf-8') as f:
        f.write(content)

def log_edit(doc_id, user_id, username, content, summary):
    """Log edit to JSONL file"""
    edit_record = {
        'document_id': doc_id,
        'user_id': user_id,
        'username': username,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'action': 'update',
        'content': content,
        'summary': summary
    }
    
    with open(EDITS_LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(edit_record) + '\n')
    
    # Store version
    version = {
        'user_id': user_id,
        'username': username,
        'timestamp': edit_record['timestamp'],
        'summary': summary,
        'content': content
    }
    document_versions[doc_id].append(version)
    
    # Keep only last 10 versions
    if len(document_versions[doc_id]) > 10:
        document_versions[doc_id] = document_versions[doc_id][-10:]

def detect_conflicts(doc_id, line_index, user_id, timestamp):
    """Detect conflicts when users edit same/nearby lines within short time window"""
    conflict_window = 2.0  # seconds
    conflict_line_range = 2  # lines
    
    conflicts = []
    for edit in recent_edits[doc_id]:
        edit_user_id, edit_line, edit_time = edit
        if edit_user_id == user_id:
            continue
        
        time_diff = abs(timestamp - edit_time)
        line_diff = abs(line_index - edit_line)
        
        if time_diff < conflict_window and line_diff <= conflict_line_range:
            conflicts.append({
                'line_index': edit_line,
                'user_id': edit_user_id,
                'timestamp': edit_time
            })
    
    # Add current edit to recent edits
    recent_edits[doc_id].append((user_id, line_index, timestamp))
    
    # Clean old edits (older than conflict window)
    current_time = time.time()
    recent_edits[doc_id] = [(uid, li, ts) for uid, li, ts in recent_edits[doc_id]
                            if current_time - ts < conflict_window * 2]
    
    return conflicts

def generate_summary(old_content, new_content):
    """Generate a short summary of changes"""
    old_lines = old_content.split('\n')
    new_lines = new_content.split('\n')
    
    diff = list(difflib.unified_diff(old_lines, new_lines, lineterm='', n=0))
    if diff:
        changes = [line for line in diff if line.startswith('+') or line.startswith('-')]
        if changes:
            return f"Changed {len(changes)} lines"
    return "Content updated"

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Find user by username
        user = None
        for uid, u in users.items():
            if u.username == username:
                user = u
                break
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Username and password are required')
            return render_template('register.html')
        
        # Check if username exists
        for uid, u in users.items():
            if u.username == username:
                flash('Username already exists')
                return render_template('register.html')
        
        # Create new user
        user_id = str(len(users) + 1)
        password_hash = generate_password_hash(password)
        user = User(user_id, username, password_hash)
        users[user_id] = user
        save_users()
        
        login_user(user)
        return redirect(url_for('dashboard'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', username=current_user.username)

@app.route('/editor/<doc_id>')
@login_required
def editor(doc_id):
    content = documents.get(doc_id, '')
    return render_template('editor.html', doc_id=doc_id, content=content, username=current_user.username)

@app.route('/api/documents', methods=['GET', 'POST'])
@login_required
def api_documents():
    if request.method == 'POST':
        # Create new document
        doc_id = f"doc_{int(time.time() * 1000)}"
        documents[doc_id] = ""
        save_document(doc_id, "")
        return jsonify({'document_id': doc_id})
    else:
        # List all documents
        doc_list = [{'id': doc_id, 'content_preview': content[:100]} 
                   for doc_id, content in documents.items()]
        return jsonify(doc_list)

@app.route('/api/documents/<doc_id>/versions')
@login_required
def api_versions(doc_id):
    versions = document_versions.get(doc_id, [])
    return jsonify(versions)

# SocketIO events
@socketio.on('connect')
def on_connect():
    # Note: Flask-Login session is available via request context
    # For SocketIO, we need to check session manually
    from flask import request, session
    with app.app_context():
        user_id = session.get('_user_id')
        if not user_id or user_id not in users:
            return False  # Reject connection
        user = users[user_id]
        emit('connected', {'user_id': user.id, 'username': user.username})

@socketio.on('join_document')
def on_join_document(data):
    from flask import request, session
    with app.app_context():
        user_id = session.get('_user_id')
        if not user_id or user_id not in users:
            return False
        user = users[user_id]
        
        doc_id = data.get('document_id')
        if doc_id:
            join_room(doc_id)
            user_presence[doc_id].add(user.id)
            
            # Send current document content
            content = documents.get(doc_id, '')
            emit('document_content', {'content': content}, room=doc_id)
            
            # Broadcast updated presence
            presence_count = len(user_presence[doc_id])
            emit('presence_update', {'count': presence_count}, room=doc_id)

@socketio.on('leave_document')
def on_leave_document(data):
    from flask import request, session
    with app.app_context():
        user_id = session.get('_user_id')
        if not user_id or user_id not in users:
            return False
        user = users[user_id]
        
        doc_id = data.get('document_id')
        if doc_id:
            leave_room(doc_id)
            user_presence[doc_id].discard(user.id)
            
            # Broadcast updated presence
            presence_count = len(user_presence[doc_id])
            emit('presence_update', {'count': presence_count}, room=doc_id)

@socketio.on('document_edit')
def on_document_edit(data):
    from flask import request, session
    with app.app_context():
        user_id = session.get('_user_id')
        if not user_id or user_id not in users:
            return False
        user = users[user_id]
        
        doc_id = data.get('document_id')
        new_content = data.get('content', '')
        
        if not doc_id:
            return
        
        # Get old content
        old_content = documents.get(doc_id, '')
        
        # Last Write Wins - update document
        documents[doc_id] = new_content
        save_document(doc_id, new_content)
        
        # Generate summary
        summary = generate_summary(old_content, new_content)
        
        # Log edit
        log_edit(doc_id, user.id, user.username, new_content, summary)
        
        # Detect conflicts
        current_time = time.time()
        new_lines = new_content.split('\n')
        line_index = len(new_lines) - 1  # Approximate line index
        
        conflicts = detect_conflicts(doc_id, line_index, user.id, current_time)
        
        # Broadcast update to all clients in the room
        emit('document_update', {
            'content': new_content,
            'user_id': user.id,
            'username': user.username,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }, room=doc_id, include_self=False)
        
        # Emit conflict event if conflicts detected
        if conflicts:
            conflict_lines = [c['line_index'] for c in conflicts]
            emit('conflict_detected', {
                'conflict_lines': conflict_lines,
                'conflicts': conflicts
            }, room=doc_id)

if __name__ == '__main__':
    load_users()
    load_documents()
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)

