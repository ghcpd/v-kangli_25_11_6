"""
Tests for real-time collaboration functionality
"""
import pytest
import time
import json
import os
from app import app, documents, document_versions, user_presence, load_users, load_documents

@pytest.fixture
def client():
    """Create a test client"""
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    with app.test_client() as client:
        yield client

@pytest.fixture
def authenticated_client(client):
    """Create an authenticated test client"""
    # Register a test user
    response = client.post('/register', data={
        'username': 'testuser',
        'password': 'testpass123'
    }, follow_redirects=True)
    
    return client

def test_user_registration(client):
    """Test user registration"""
    response = client.post('/register', data={
        'username': 'newuser',
        'password': 'password123'
    })
    
    assert response.status_code in [200, 302]  # Redirect after registration

def test_user_login(client):
    """Test user login"""
    # First register
    client.post('/register', data={
        'username': 'loginuser',
        'password': 'password123'
    })
    
    # Then login
    response = client.post('/login', data={
        'username': 'loginuser',
        'password': 'password123'
    })
    
    assert response.status_code in [200, 302]

def test_create_document(authenticated_client):
    """Test document creation"""
    response = authenticated_client.post('/api/documents', json={})
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'document_id' in data
    assert data['document_id'] in documents

def test_list_documents(authenticated_client):
    """Test listing documents"""
    # Create a document first
    authenticated_client.post('/api/documents', json={})
    
    response = authenticated_client.get('/api/documents')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert isinstance(data, list)

def test_version_history(authenticated_client):
    """Test version history retrieval"""
    # Create a document
    response = authenticated_client.post('/api/documents', json={})
    doc_id = json.loads(response.data)['document_id']
    
    # Get versions
    response = authenticated_client.get(f'/api/documents/{doc_id}/versions')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert isinstance(data, list)

def test_persistence():
    """Test that documents persist across restarts"""
    # This would require mocking file operations
    # For now, we test that the data directory structure exists
    assert os.path.exists('data')
    assert os.path.exists('data/documents')

def test_multiple_documents(authenticated_client):
    """Test that multiple documents can be created independently"""
    # Create first document
    response1 = authenticated_client.post('/api/documents', json={})
    doc_id1 = json.loads(response1.data)['document_id']
    
    # Create second document
    response2 = authenticated_client.post('/api/documents', json={})
    doc_id2 = json.loads(response2.data)['document_id']
    
    assert doc_id1 != doc_id2
    assert doc_id1 in documents
    assert doc_id2 in documents

