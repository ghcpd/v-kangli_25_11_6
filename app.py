import os
import json
import time
from datetime import datetime, timezone
from threading import Lock

from flask import Flask, render_template, request, redirect, url_for, flash
from flask import send_from_directory
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_socketio import SocketIO, emit, join_room, leave_room

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
EDITS_FILE = os.path.join(DATA_DIR, 'document_edits.jsonl')

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# In-memory stores
documents = {}  # doc_id -> content
versions = {}   # doc_id -> list of version records (keep last 10)
presence = {}   # doc_id -> set of user ids
last_edit_lock = Lock()

def append_edit_record(record):
    with open(EDITS_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record, ensure_ascii=False) + '\n')

def load_edits_on_start():
    if not os.path.exists(EDITS_FILE):
        open(EDITS_FILE, 'a').close()
        return
    with open(EDITS_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            doc_id = rec.get('document_id')
            if doc_id is None:
                continue
            documents.setdefault(doc_id, rec.get('content_snapshot', ''))
            versions.setdefault(doc_id, [])
            versions[doc_id].append(rec)
            # trim
            if len(versions[doc_id]) > 10:
                versions[doc_id] = versions[doc_id][-10:]


app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret'
socketio = SocketIO(app, manage_session=False)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

# very simple user store (in-memory)
USERS = {}

class User(UserMixin):
    def __init__(self, id_, username):
        self.id = id_
        self.username = username

    def get_id(self):
        return str(self.id)


@login_manager.user_loader
def load_user(user_id):
    u = USERS.get(user_id)
    if not u:
        return None
    return User(u['id'], u['username'])


@app.route('/')
@login_required
def index():
    docs = list(documents.keys())
    return render_template('index.html', documents=docs)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if not username or not password:
            flash('Provide username and password')
            return redirect(url_for('register'))
        user_id = str(len(USERS) + 1)
        USERS[user_id] = {'id': user_id, 'username': username, 'password': password}
        login_user(User(user_id, username))
        return redirect(url_for('index'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        for uid, u in USERS.items():
            if u['username'] == username and u['password'] == password:
                login_user(User(u['id'], u['username']))
                return redirect(url_for('index'))
        flash('Invalid credentials')
        return redirect(url_for('login'))
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/doc/<doc_id>')
@login_required
def edit_doc(doc_id):
    documents.setdefault(doc_id, '')
    versions.setdefault(doc_id, [])
    return render_template('editor.html', document_id=doc_id)


@app.route('/doc/new', methods=['POST'])
@login_required
def create_doc():
    doc_id = request.form.get('doc_id', '').strip()
    if not doc_id:
        flash('Document id required')
        return redirect(url_for('index'))
    # avoid directory traversal or weird ids
    if '/' in doc_id or '..' in doc_id:
        flash('Invalid document id')
        return redirect(url_for('index'))
    # create if not exists
    documents.setdefault(doc_id, '')
    versions.setdefault(doc_id, [])
    return redirect(url_for('edit_doc', doc_id=doc_id))


@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)


@socketio.on('join')
def on_join(data):
    doc_id = data.get('document_id')
    join_room(doc_id)
    presence.setdefault(doc_id, set()).add(current_user.get_id())
    emit('presence', {'count': len(presence[doc_id])}, room=doc_id)
    # send current content and versions
    emit('document', {'document_id': doc_id, 'content': documents.get(doc_id, ''), 'versions': versions.get(doc_id, [])}, room=request.sid)


@socketio.on('leave')
def on_leave(data):
    doc_id = data.get('document_id')
    leave_room(doc_id)
    s = presence.get(doc_id, set())
    s.discard(current_user.get_id())
    emit('presence', {'count': len(s)}, room=doc_id)


def detect_conflicts(doc_id, new_content, editor, timestamp):
    # naive conflict detection: if last version timestamp within 2s and line indices overlap
    conflicted_lines = set()
    last_versions = versions.get(doc_id, [])
    if not last_versions:
        return list(conflicted_lines)
    last = last_versions[-1]
    try:
        last_ts = datetime.fromisoformat(last['timestamp'].replace('Z', '+00:00'))
    except Exception:
        return []
    now_ts = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    delta = (now_ts - last_ts).total_seconds()
    if abs(delta) > 2:
        return []
    # compare line ranges
    old_lines = last.get('content_snapshot', '').splitlines()
    new_lines = new_content.splitlines()
    maxl = max(len(old_lines), len(new_lines))
    for i in range(maxl):
        o = old_lines[i] if i < len(old_lines) else ''
        n = new_lines[i] if i < len(new_lines) else ''
        if o != n:
            conflicted_lines.add(i)
    return list(conflicted_lines)


@socketio.on('edit')
def on_edit(data):
    doc_id = data.get('document_id')
    content = data.get('content', '')
    editor = current_user.username if current_user.is_authenticated else 'anonymous'
    timestamp = datetime.utcnow().replace(tzinfo=timezone.utc).isoformat().replace('+00:00', 'Z')

    # LWW: accept this edit as authoritative
    with last_edit_lock:
        documents[doc_id] = content
        # version record
        summary = data.get('summary','')
        rec = {'document_id': doc_id, 'editor': editor, 'timestamp': timestamp, 'summary': summary, 'content_snapshot': content}
        versions.setdefault(doc_id, []).append(rec)
        if len(versions[doc_id]) > 10:
            versions[doc_id] = versions[doc_id][-10:]
        append_edit_record(rec)

        # conflict detection
        conflicted = detect_conflicts(doc_id, content, editor, timestamp)
        if conflicted:
            emit('conflict', {'document_id': doc_id, 'lines': conflicted, 'editor': editor}, room=doc_id)

        # broadcast updated content to room
        emit('document_update', {'document_id': doc_id, 'content': content, 'editor': editor, 'timestamp': timestamp}, room=doc_id)


if __name__ == '__main__':
    load_edits_on_start()
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
