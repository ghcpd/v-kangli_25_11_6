import os
import json
import tempfile
from datetime import datetime, timezone

import pytest

import app as appmod


def test_append_and_load(tmp_path, monkeypatch):
    d = tmp_path / 'data'
    d.mkdir()
    f = d / 'document_edits.jsonl'
    monkeypatch.setattr(appmod, 'DATA_DIR', str(d))
    monkeypatch.setattr(appmod, 'EDITS_FILE', str(f))
    # ensure loads without error
    appmod.load_edits_on_start()
    # append one record
    rec = {'document_id': 't1', 'editor': 'u1', 'timestamp': datetime.utcnow().replace(tzinfo=timezone.utc).isoformat().replace('+00:00','Z'), 'summary':'s', 'content_snapshot':'hello'}
    appmod.append_edit_record(rec)
    # reload
    appmod.documents.clear()
    appmod.versions.clear()
    appmod.load_edits_on_start()
    assert appmod.documents.get('t1') == 'hello'
    assert len(appmod.versions.get('t1', [])) == 1


def test_detect_conflict():
    appmod.versions.clear()
    now = datetime.utcnow().replace(tzinfo=timezone.utc).isoformat().replace('+00:00','Z')
    rec = {'document_id':'d','editor':'a','timestamp':now,'summary':'','content_snapshot':'line1\nline2'}
    appmod.versions.setdefault('d',[]).append(rec)
    # change line2 within 2 seconds
    ts = now
    conflicted = appmod.detect_conflicts('d', 'line1\nmodified', 'b', ts)
    assert 1 in conflicted
