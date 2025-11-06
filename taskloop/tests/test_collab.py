import time
import json
import os
import uuid
from taskloop.app import app, socketio, docs, record_edit, EDITS_FILE


def test_realtime_broadcast(monkeypatch):
    # Create a fresh doc
    doc_id = str(uuid.uuid4())
    docs[doc_id] = {'id': doc_id, 'title': 'TestDoc', 'content': '', 'versions': []}
    # Create two test clients
    client1 = socketio.test_client(app)
    client2 = socketio.test_client(app)

    client1.emit('join', {'doc_id': doc_id, 'username': 'alice'})
    client2.emit('join', {'doc_id': doc_id, 'username': 'bob'})

    # Send edit from client1
    content1 = 'Hello world\nLine 2'
    client1.emit('edit', {'doc_id': doc_id, 'content': content1, 'username': 'alice'})

    # Allow server to process
    time.sleep(0.1)

    # client2 should have received an update
    received = client2.get_received()
    asserts = [x for x in received if x['name'] == 'update']
    assert len(asserts) >= 1
    assert asserts[-1]['args'][0]['content'] == content1

    client1.disconnect()
    client2.disconnect()


def test_persistence_and_logging(tmp_path):
    doc_id = str(uuid.uuid4())
    content = 'Persistent edit test'
    user = 'tester'
    # perform an edit
    record_edit(doc_id, content, user, 'persistence test')
    # read the last line from edits file
    with open(EDITS_FILE, 'r', encoding='utf-8') as f:
        lines = [l for l in f.read().splitlines() if l.strip()]
    assert any(doc_id in l and 'persistence test' in l for l in lines)


def test_conflict_detection():
    doc_id = str(uuid.uuid4())
    docs[doc_id] = {'id': doc_id, 'title': 'ConflictDoc', 'content': 'A\nB\nC', 'versions': []}
    client1 = socketio.test_client(app)
    client2 = socketio.test_client(app)
    client1.emit('join', {'doc_id': doc_id, 'username': 'alice'})
    client2.emit('join', {'doc_id': doc_id, 'username': 'bob'})

    # edit line 1 from alice
    c1 = 'X\nB\nC'
    client1.emit('edit', {'doc_id': doc_id, 'content': c1, 'username': 'alice'})
    # edit line 1 from bob within conflict window
    client2.emit('edit', {'doc_id': doc_id, 'content': 'Y\nB\nC', 'username': 'bob'})

    time.sleep(0.2)
    # At least one conflict event should be present
    # Check both clients received 'conflict'
    r1 = [m for m in client1.get_received() if m['name'] == 'conflict']
    r2 = [m for m in client2.get_received() if m['name'] == 'conflict']
    assert len(r1) >= 1 or len(r2) >= 1

    client1.disconnect()
    client2.disconnect()


def test_presence_counts():
    doc_id = str(uuid.uuid4())
    docs[doc_id] = {'id': doc_id, 'title': 'PresenceDoc', 'content': '', 'versions': []}
    client1 = socketio.test_client(app)
    client1.emit('join', {'doc_id': doc_id, 'username': 'alice'})
    time.sleep(0.05)
    client2 = socketio.test_client(app)
    client2.emit('join', {'doc_id': doc_id, 'username': 'bob'})
    time.sleep(0.05)
    r = client1.get_received()
    pres_msgs = [m for m in r if m['name'] == 'presence']
    assert any(m['args'][0]['count'] >= 2 for m in pres_msgs)
    client1.disconnect()
    client2.disconnect()
