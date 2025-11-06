import os
import time
import json
from app import app, socketio, users, documents, LOG_FILE
import tempfile


def setup_module(module):
    # ensure clean state
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
    users.clear()
    documents.clear()


def test_register_and_login():
    client = app.test_client()
    # register user a
    resp = client.post('/register', data={'username': 'alice', 'password': 'pass'})
    assert resp.status_code in (302, 200)
    assert 'alice' in users

    # login
    resp = client.post('/login', data={'username': 'alice', 'password': 'pass'})
    assert resp.status_code in (302, 200)


def _create_doc_and_socket(username='alice'):
    client = app.test_client()
    # login
    client.post('/login', data={'username': username, 'password': 'pass'})
    # create document
    client.post('/document/new', data={'doc_id': 'testdoc'})
    assert 'testdoc' in documents
    socket_client = socketio.test_client(app, flask_test_client=client)
    return client, socket_client


def test_collaboration_and_conflict():
    # ensure two users
    users['bob'] = {'password_hash': users['alice']['password_hash']} if 'alice' in users else {'password_hash': users.get('alice', {}).get('password_hash', '')}

    client_a, sock_a = _create_doc_and_socket('alice')
    client_b, sock_b = _create_doc_and_socket('bob')

    # Join document
    sock_a.emit('join', {'doc_id': 'testdoc'})
    sock_b.emit('join', {'doc_id': 'testdoc'})
    time.sleep(0.1)

    # initial edit by A
    sock_a.emit('edit', {'doc_id': 'testdoc', 'content': 'line1\nline2', 'summary': 'A edit', 'lines_changed': [0,1], 'timestamp': time.time()})
    time.sleep(0.1)
    # ensure bob got update
    received_b = sock_b.get_received()
    assert any(m['name']=='update' for m in received_b)

    # now bob and alice both edit the same line quickly to cause conflict
    t0 = time.time()
    sock_a.emit('edit', {'doc_id': 'testdoc', 'content': 'line1 changed by A\nline2', 'summary': 'A edit 2', 'lines_changed': [0,0], 'timestamp': t0})
    sock_b.emit('edit', {'doc_id': 'testdoc', 'content': 'line1 changed by B\nline2', 'summary': 'B edit 2', 'lines_changed': [0,0], 'timestamp': t0 + 0.5})
    time.sleep(0.2)

    events_a = sock_a.get_received()
    events_b = sock_b.get_received()

    # conflict event should be present
    assert any(e['name']=='conflict' for e in events_a) or any(e['name']=='conflict' for e in events_b)

    # content resolved by LWW (last write wins -> B)
    assert documents['testdoc']['content'].startswith('line1 changed by B')

    # JSONL file created
    assert os.path.exists(LOG_FILE)
    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        lines = list(f)
        assert len(lines) >= 3

    # cleanup
    sock_a.disconnect()
    sock_b.disconnect()
