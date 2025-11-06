import os
import json
import time
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin, current_user
from flask_socketio import SocketIO, join_room, leave_room, emit
from werkzeug.security import generate_password_hash, check_password_hash

# Basic Flask setup
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_secret')

socketio = SocketIO(app, cors_allowed_origins='*')
login_manager = LoginManager(app)
login_manager.login_view = 'login'

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
DOCS_DIR = os.path.join(DATA_DIR, 'docs')
LOG_FILE = os.path.join(DATA_DIR, 'document_edits.jsonl')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')

os.makedirs(DOCS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

# In-memory stores
documents = {}  # doc_id -> {content: str, versions: list}
clients_in_doc = {}  # doc_id -> set(session_ids)

# Simple user store
class User(UserMixin):
    def __init__(self, username, password_hash):
        self.id = username
        self.password_hash = password_hash

users = {}


@login_manager.user_loader
def load_user(user_id):
    data = users.get(user_id)
    return User(user_id, data['password_hash']) if data else None


# Persistence helpers

def append_log(record):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record) + "\n")


def save_doc_content(doc_id):
    path = os.path.join(DOCS_DIR, f'{doc_id}.txt')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(documents[doc_id]['content'])


def load_data():
    # Load users
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            u = json.load(f)
            users.update(u)

    # Load edits and reconstruct docs
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                doc_id = rec['doc_id']
                content = rec['content']
                if doc_id not in documents:
                    documents[doc_id] = {'content': content, 'versions': []}
                else:
                    documents[doc_id]['content'] = content
                # Keep at most 10 versions
                documents[doc_id]['versions'].append(rec)
                documents[doc_id]['versions'] = documents[doc_id]['versions'][-10:]
                # Save content separately
                save_doc_content(doc_id)


load_data()


# HTTP routes
@app.route('/')
@login_required
def index():
    # list documents
    doc_list = [{'id': k, 'user_count': len(clients_in_doc.get(k, set()))} for k in documents.keys()]
    return render_template('index.html', docs=doc_list)


@app.route('/document/new', methods=['POST'])
@login_required
def new_document():
    doc_id = request.form.get('doc_id') or f'doc_{int(time.time())}'
    if doc_id in documents:
        flash('Document already exists')
        return redirect(url_for('index'))
    documents[doc_id] = {'content': '', 'versions': []}
    save_doc_content(doc_id)
    return redirect(url_for('edit_document', doc_id=doc_id))


@app.route('/document/<doc_id>')
@login_required
def edit_document(doc_id):
    if doc_id not in documents:
        return "Document not found", 404
    doc = documents[doc_id]
    user_count = len(clients_in_doc.get(doc_id, set()))
    return render_template('editor.html', doc_id=doc_id, content=doc['content'], user_count=user_count)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users:
            flash('User exists')
            return redirect(url_for('register'))
        users[username] = {'password_hash': generate_password_hash(password)}
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(users, f)
        flash('Registered. Please login.')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = users.get(username)
        if user and check_password_hash(user['password_hash'], password):
            u = User(username, user['password_hash'])
            login_user(u)
            return redirect(url_for('index'))
        flash('Invalid credentials')
        return redirect(url_for('login'))
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/api/history/<doc_id>')
@login_required
def api_history(doc_id):
    if doc_id not in documents:
        return jsonify([])
    return jsonify(documents[doc_id]['versions'])


# SocketIO events

@socketio.on('join')
def on_join(data):
    doc_id = data.get('doc_id')
    if not doc_id or doc_id not in documents:
        return
    join_room(doc_id)
    sid = request.sid
    clients_in_doc.setdefault(doc_id, set()).add(sid)
    emit('presence', {'count': len(clients_in_doc[doc_id])}, room=doc_id)


@socketio.on('leave')
def on_leave(data):
    doc_id = data.get('doc_id')
    if not doc_id or doc_id not in documents:
        return
    sid = request.sid
    leave_room(doc_id)
    clients_in_doc.get(doc_id, set()).discard(sid)
    emit('presence', {'count': len(clients_in_doc.get(doc_id, set()))}, room=doc_id)


# helper: conflict detection

def detect_conflict(doc_id, incoming_start_line, incoming_end_line, timestamp):
    # naive: check last version timestamp and changed lines
    versions = documents[doc_id]['versions']
    if not versions:
        return None
    last = versions[-1]
    last_ts = last['timestamp']
    last_lines = last['lines_changed'] if 'lines_changed' in last else None
    if not last_lines:
        return None
    # if time difference < 5s and overlapping line ranges -> conflict
    if abs(timestamp - last_ts) < 5:
        a0, a1 = incoming_start_line, incoming_end_line
        b0, b1 = last_lines
        if a0 <= b1 and b0 <= a1:
            return {'start': max(a0, b0), 'end': min(a1, b1)}
    return None


@socketio.on('edit')
def on_edit(data):
    # Data must include doc_id, content, summary, lines_changed (start,end)
    doc_id = data.get('doc_id')
    content = data.get('content', '')
    summary = data.get('summary', '')
    lines_changed = data.get('lines_changed', [0, 0])
    timestamp = data.get('timestamp') or time.time()
    if not doc_id or doc_id not in documents:
        return
    # Conflict detection
    conflict = detect_conflict(doc_id, lines_changed[0], lines_changed[1], timestamp)
    record = {
        'doc_id': doc_id,
        'user': current_user.get_id() if current_user.is_authenticated else 'anon',
        'timestamp': timestamp,
        'content': content,
        'summary': summary,
        'lines_changed': lines_changed
    }
    documents[doc_id]['content'] = content
    docs_versions = documents[doc_id]['versions']
    docs_versions.append(record)
    documents[doc_id]['versions'] = docs_versions[-10:]
    append_log(record)
    save_doc_content(doc_id)
    # LWW: broadcast the update
    emit('update', {'content': content, 'user': record['user']}, room=doc_id)
    if conflict:
        emit('conflict', {'start': conflict['start'], 'end': conflict['end']}, room=doc_id)


if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
