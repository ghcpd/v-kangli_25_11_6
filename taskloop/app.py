import os
# Disable eventlet greendns when dnspython releases break attribute names
# Eventlet's greendns expects older dnspython modules; disable to avoid import errors
os.environ.setdefault('EVENTLET_NO_GREENDNS', 'yes')
import json
import time
import uuid
from datetime import datetime
from functools import wraps
from difflib import unified_diff

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
EDITS_FILE = os.path.join(DATA_DIR, 'document_edits.jsonl')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR, exist_ok=True)

# Ensure edit log file exists
with open(EDITS_FILE, 'a', encoding='utf-8') as f:
    pass

if not os.path.exists(USERS_FILE):
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump({}, f)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'secret-key-for-dev')

socketio = SocketIO(app, cors_allowed_origins='*')
login_manager = LoginManager()
login_manager.init_app(app)
# redirect unauthorized users to the login page instead of returning 401
login_manager.login_view = 'login'

# In-memory data structures
# docs: id -> {id, title, content, versions: [{user,timestamp,summary}] }
docs = {}
# line_edit_times: doc_id -> {line_index: (timestamp, username)}
line_edit_times = {}
# clients presence tracked by socket id
presence = {}

CONFLICT_WINDOW_SECONDS = 2.0
MAX_VERSIONS = 10

class User(UserMixin):
    def __init__(self, id, username, password_hash):
        self.id = id
        self.username = username
        self.password_hash = password_hash

    def get_id(self):
        return self.id

# --- user persistence ---

def load_users():
    try:
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        data = {}
    users = {}
    for uid, info in data.items():
        users[uid] = User(uid, info['username'], info['password_hash'])
    return users

def save_user(uid, username, password_hash):
    with open(USERS_FILE, 'r+', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except Exception:
            data = {}
        data[uid] = {'username': username, 'password_hash': password_hash}
        f.seek(0)
        f.truncate()
        json.dump(data, f)

users = load_users()

@login_manager.user_loader
def load_user(uid):
    return users.get(uid)

# --- persistence and reconstruction ---

def append_edit_record(record):
    with open(EDITS_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record, default=str) + '\n')


def load_edits_and_reconstruct():
    global docs
    docs = {}
    if not os.path.exists(EDITS_FILE):
        return
    with open(EDITS_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            doc_id = rec['doc_id']
            if doc_id not in docs:
                docs[doc_id] = {
                    'id': doc_id,
                    'title': rec.get('title') or f'Document {doc_id}',
                    'content': rec.get('content', ''),
                    'versions': []
                }
            # append version
            docs[doc_id]['content'] = rec.get('content', docs[doc_id]['content'])
            vers = docs[doc_id]['versions']
            vers.append({'user': rec.get('user'), 'timestamp': rec.get('timestamp'), 'summary': rec.get('summary', '')})
            if len(vers) > MAX_VERSIONS:
                vers.pop(0)

load_edits_and_reconstruct()

# --- utility functions ---

def make_summary(old, new):
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    diff = unified_diff(old_lines, new_lines, lineterm='')
    summary = '\n'.join(list(diff)[:10])
    return summary if summary else 'no visible change'


def record_edit(doc_id, content, user, summary, title=None):
    timestamp = datetime.utcnow().isoformat()+'Z'
    rec = {'doc_id': doc_id, 'title': title, 'content': content, 'user': user, 'timestamp': timestamp, 'summary': summary}
    append_edit_record(rec)
    if doc_id not in docs:
        docs[doc_id] = {'id': doc_id, 'title': title or f'Document {doc_id}', 'content': content, 'versions': []}
    docs[doc_id]['content'] = content
    docs[doc_id]['versions'].append({'user': user, 'timestamp': timestamp, 'summary': summary})
    if len(docs[doc_id]['versions']) > MAX_VERSIONS:
        docs[doc_id]['versions'].pop(0)

# --- conflict detection ---

def detect_conflicts(doc_id, old_text, new_text, username, now_ts):
    # compute changed line indices
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    changed_lines = set()
    max_lines = max(len(old_lines), len(new_lines))
    for i in range(max_lines):
        o = old_lines[i] if i < len(old_lines) else ''
        n = new_lines[i] if i < len(new_lines) else ''
        if o != n:
            changed_lines.add(i)
    conflicts = []
    if doc_id not in line_edit_times:
        line_edit_times[doc_id] = {}
    for li in changed_lines:
        prev = line_edit_times[doc_id].get(li)
        if prev:
            prev_ts, prev_user = prev
            if now_ts - prev_ts < CONFLICT_WINDOW_SECONDS and prev_user != username:
                conflicts.append(li)
        # update last edit for the line
        line_edit_times[doc_id][li] = (now_ts, username)
    return conflicts

# --- routes ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('docs_list'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        # simple uniqueness check
        if any(u.username == username for u in users.values()):
            flash('Username already exists', 'danger')
            return redirect(url_for('register'))
        uid = str(uuid.uuid4())
        users[uid] = User(uid, username, generate_password_hash(password))
        save_user(uid, username, users[uid].password_hash)
        flash('Registered, please log in', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        candidate = None
        for u in users.values():
            if u.username == username:
                candidate = u
                break
        if not candidate or not check_password_hash(candidate.password_hash, password):
            flash('Invalid username/password', 'danger')
            return redirect(url_for('login'))
        login_user(candidate)
        flash('Logged in', 'success')
        return redirect(url_for('docs_list'))
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/docs', methods=['GET', 'POST'])
@login_required
def docs_list():
    if request.method == 'POST':
        title = request.form.get('title', f'Document {len(docs)+1}')
        doc_id = str(uuid.uuid4())
        docs[doc_id] = {'id': doc_id, 'title': title, 'content': '', 'versions': []}
        # initial record
        record_edit(doc_id, '', current_user.username, 'created document', title)
        return redirect(url_for('edit_doc', doc_id=doc_id))
    return render_template('docs.html', docs=list(docs.values()))

@app.route('/docs/<doc_id>')
@login_required
def edit_doc(doc_id):
    doc = docs.get(doc_id)
    if not doc:
        return 'Document not found', 404
    return render_template('editor.html', doc=doc)

@app.route('/history/<doc_id>')
@login_required
def history(doc_id):
    doc = docs.get(doc_id)
    if not doc:
        return jsonify({'versions': []})
    return jsonify({'versions': doc['versions'][-MAX_VERSIONS:]})

# --- socket handlers ---

@socketio.on('join')
def handle_join(data):
    doc_id = data.get('doc_id')
    username = data.get('username') or 'anonymous'
    room = f'doc_{doc_id}'
    join_room(room)
    sid = request.sid
    presence.setdefault(doc_id, set()).add(sid)
    emit('presence', {'count': len(presence[doc_id])}, room=room)

@socketio.on('leave')
def handle_leave(data):
    doc_id = data.get('doc_id')
    room = f'doc_{doc_id}'
    sid = request.sid
    leave_room(room)
    if doc_id in presence and sid in presence[doc_id]:
        presence[doc_id].remove(sid)
    emit('presence', {'count': len(presence.get(doc_id, []))}, room=room)

@socketio.on('edit')
def handle_edit(data):
    doc_id = data.get('doc_id')
    content = data.get('content', '')
    username = data.get('username', 'anonymous')
    timestamp = time.time()
    doc = docs.get(doc_id, {'content': ''})
    old_content = doc.get('content', '')
    summary = data.get('summary') or make_summary(old_content, content)
    conflicts = detect_conflicts(doc_id, old_content, content, username, timestamp)
    record_edit(doc_id, content, username, summary, title=doc.get('title'))
    room = f'doc_{doc_id}'
    socketio.emit('update', {'content': content, 'user': username, 'timestamp': datetime.utcnow().isoformat()+'Z'}, room=room)
    if conflicts:
        socketio.emit('conflict', {'lines': conflicts, 'user': username}, room=room)

# disconnection housekeeping
@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    # remove sid from presence for all docs
    for doc_id, sids in list(presence.items()):
        if sid in sids:
            sids.remove(sid)
            room = f'doc_{doc_id}'
            socketio.emit('presence', {'count': len(sids)}, room=room)

# --- startup helpers for tests and run ---

def create_sample_documents():
    if not docs:
        doc_id = str(uuid.uuid4())
        docs[doc_id] = {'id': doc_id, 'title': 'Sample', 'content': 'Start writing!', 'versions': []}
        record_edit(doc_id, 'Start writing!', 'system', 'initial sample')

if __name__ == '__main__':
    create_sample_documents()
    socketio.run(app, host='0.0.0.0', port=5000)
