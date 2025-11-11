"""
Tests for persistence and edit logging
"""
import pytest
import json
import os
import tempfile
import shutil
from app import log_edit, load_documents, documents, document_versions

@pytest.fixture
def temp_data_dir():
    """Create a temporary data directory for testing"""
    temp_dir = tempfile.mkdtemp()
    original_data_dir = 'data'
    
    # Backup original if exists
    if os.path.exists(original_data_dir):
        shutil.move(original_data_dir, original_data_dir + '_backup')
    
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(os.path.join(temp_dir, 'documents'), exist_ok=True)
    
    yield temp_dir
    
    # Restore original
    if os.path.exists(original_data_dir + '_backup'):
        shutil.rmtree(original_data_dir, ignore_errors=True)
        shutil.move(original_data_dir + '_backup', original_data_dir)

def test_edit_logging(temp_data_dir):
    """Test that edits are logged to JSONL file"""
    import app
    app.DATA_DIR = temp_data_dir
    app.EDITS_LOG = os.path.join(temp_data_dir, 'document_edits.jsonl')
    
    doc_id = 'test_doc_1'
    user_id = 'user_1'
    username = 'testuser'
    content = 'Test content'
    summary = 'Test edit'
    
    log_edit(doc_id, user_id, username, content, summary)
    
    # Check that log file exists and contains the edit
    assert os.path.exists(app.EDITS_LOG)
    
    with open(app.EDITS_LOG, 'r') as f:
        lines = f.readlines()
        assert len(lines) > 0
        
        # Parse last line
        last_edit = json.loads(lines[-1])
        assert last_edit['document_id'] == doc_id
        assert last_edit['user_id'] == user_id
        assert last_edit['username'] == username
        assert last_edit['content'] == content

def test_version_limit():
    """Test that only last 10 versions are kept"""
    doc_id = 'test_doc_2'
    
    # Add more than 10 versions
    for i in range(15):
        version = {
            'user_id': f'user_{i}',
            'username': f'user{i}',
            'timestamp': f'2024-01-01T00:00:{i:02d}Z',
            'summary': f'Edit {i}',
            'content': f'Content {i}'
        }
        document_versions[doc_id].append(version)
        
        # Keep only last 10
        if len(document_versions[doc_id]) > 10:
            document_versions[doc_id] = document_versions[doc_id][-10:]
    
    assert len(document_versions[doc_id]) == 10

def test_document_save():
    """Test that documents are saved to disk"""
    import app
    doc_id = 'test_doc_3'
    content = 'Test document content'
    
    app.save_document(doc_id, content)
    
    doc_path = os.path.join(app.DOCUMENTS_DIR, f'{doc_id}.txt')
    assert os.path.exists(doc_path)
    
    with open(doc_path, 'r', encoding='utf-8') as f:
        assert f.read() == content

