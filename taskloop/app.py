import os
import json
import uuid
import time
from datetime import datetime
from collections import defaultdict, deque

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_socketio import SocketIO, join_room, leave_room, emit

# ...existing code...

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(DATA_DIR, exist_ok=True)
DOCS_FILE = os.path.join(DATA_DIR, 'documents.json')
EDITS_LOG = os.path.join(DATA_DIR, 'document_edits.jsonl')

socketio = SocketIO(app, cors_allowed_origins='*')
login = LoginManager(app)

# In-memory stores (reconstructed from JSONL on start)
documents = {}  # doc_id -> {id, title, content}
history = defaultdict(lambda: deque(maxlen=10))  # doc_id -> deque of versions
presence = defaultdict(set)  # doc_id -> set of session ids

# Simple user store (persisting minimally to a users.json)
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
if os.path.exists(USERS_FILE):
    with open(USERS_FILE, 'r', encoding='utf-8') as f:
        users_db = json.load(f)
else:
    users_db = {}

class User(UserMixin):
    def __init__(self, id_, username):
        self.id = id_
        self.username = username

@login.user_loader
def load_user(user_id):
    u = users_db.get(user_id)
    if not u:
        return None
    return User(user_id, u['username'])

# Utility: append edit to JSONL

def append_edit(doc_id, user, content, summary=""):
    entry = {
        'doc_id': doc_id,
        'user': user,
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'content': content,
        'summary': summary,
    }
    with open(EDITS_LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    # add to in-memory history
    history[doc_id].append(entry)
    # persist document content
    documents[doc_id]['content'] = content
    save_documents()


def save_users():
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_db, f, indent=2, ensure_ascii=False)


def save_documents():
    with open(DOCS_FILE, 'w', encoding='utf-8') as f:
        json.dump(documents, f, indent=2, ensure_ascii=False)

# reconstruct from edits log
if os.path.exists(EDITS_LOG):
    with open(EDITS_LOG, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                e = json.loads(line)
                d = e['doc_id']
                if d not in documents:
                    documents[d] = {'id': d, 'title': f'Doc {d}', 'content': ''}
                documents[d]['content'] = e['content']
                history[d].append(e)
            except Exception as ex:
                print('failed to load edit:', ex)

# If no docs, create a sample
if not documents:
    sample_id = str(uuid.uuid4())
    documents[sample_id] = {'id': sample_id, 'title': 'Welcome', 'content': 'Welcome to Task Loop!'}
    save_documents()

# Routes
@app.route('/')
@login_required
def index():
    return render_template('index.html', documents=list(documents.values()))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        uid = str(uuid.uuid4())
        users_db[uid] = {'username': username, 'password': password}
        save_users()
        flash('Registered. Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login_route():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        for uid,u in users_db.items():
            if u['username']==username and u['password']==password:
                user = User(uid, username)
                login_user(user)
                return redirect(url_for('index'))
        flash('Invalid creds')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login_route'))

@app.route('/create_doc', methods=['POST'])
@login_required
def create_doc():
    title = request.form.get('title','Untitled')
    doc_id = str(uuid.uuid4())
    documents[doc_id] = {'id': doc_id, 'title': title, 'content': ''}
    save_documents()
    return redirect(url_for('editor', doc_id=doc_id))

@app.route('/doc/<doc_id>')
@login_required
def editor(doc_id):
    doc = documents.get(doc_id)
    if not doc:
        return 'Not found', 404
    return render_template('editor.html', doc=doc, history=list(history[doc_id]))

@app.route('/api/history/<doc_id>')
@login_required
def get_history(doc_id):
    return jsonify(list(history[doc_id]))

@app.route('/health')
def health():
    return jsonify({'status':'ok', 'message': 'Task Loop alive'})

# SocketIO events
@socketio.on('join')
def on_join(data):
    doc_id = data['doc_id']
    room = f'doc_{doc_id}'
    join_room(room)
    presence[doc_id].add(request.sid)
    emit('presence', {'count': len(presence[doc_id])}, room=room)
    emit('document', {'content': documents[doc_id]['content']})

@socketio.on('leave')
def on_leave(data):
    doc_id = data['doc_id']
    room = f'doc_{doc_id}'
    leave_room(room)
    presence[doc_id].discard(request.sid)
    emit('presence', {'count': len(presence[doc_id])}, room=room)

@socketio.on('edit')
def on_edit(data):
    doc_id = data['doc_id']
    content = data['content']
    ts = time.time()
    user = current_user.username if current_user.is_authenticated else 'anon'
    # conflict detection: check if last edits in history close by time and line
    conflict = detect_conflict(doc_id, content, ts)
    append_edit(doc_id, user, content, summary=data.get('summary',''))
    room = f'doc_{doc_id}'
    emit('update', {'content': content, 'user': user}, room=room)
    if conflict:
        emit('conflict', {'lines': conflict}, room=room)

def detect_conflict(doc_id, new_content, ts):
    # simple: if last edit within 3 seconds and line index overlaps
    if not history[doc_id]:
        return []
    last = history[doc_id][-1]
    last_ts = datetime.fromisoformat(last['timestamp'].replace('Z',''))
    if abs((datetime.utcnow() - last_ts).total_seconds()) > 3:
        return []
    # compare line-wise
    last_lines = last['content'].splitlines()
    new_lines = new_content.splitlines()
    conflicted = []
    for i in range(min(len(last_lines), len(new_lines))):
        if last_lines[i] != new_lines[i]:
            conflicted.append(i)
    return conflicted

if __name__ == '__main__':
    # Disable the reloader to prevent multiple processes on Windows
    socketio.run(app, debug=True, host='0.0.0.0', port=5000, use_reloader=False)
