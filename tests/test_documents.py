"""Tests for document management functionality."""
import pytest
from app import db
from app.models import Document


class TestDocumentManagement:
    """Test document creation and management."""

    def test_create_document(self, client, sample_user):
        """Test document creation."""
        # Login
        client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        })
        
        # Create document
        response = client.post('/document/create', json={
            'title': 'Test Document'
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'id' in data
        assert 'slug' in data
        assert data['title'] == 'Test Document'

    def test_create_document_with_auto_slug(self, client, sample_user):
        """Test that document creates unique slug."""
        client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        })
        
        # Create first document
        response1 = client.post('/document/create', json={
            'title': 'My Document'
        })
        slug1 = response1.get_json()['slug']
        
        # Create second document with similar title
        response2 = client.post('/document/create', json={
            'title': 'My Document'
        })
        slug2 = response2.get_json()['slug']
        
        # Slugs should be different
        assert slug1 != slug2

    def test_view_dashboard(self, client, sample_user):
        """Test viewing dashboard with documents."""
        # Login
        client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        })
        
        # Create document
        client.post('/document/create', json={
            'title': 'Test Document'
        })
        
        # View dashboard
        response = client.get('/')
        
        assert response.status_code == 200
        assert b'Test Document' in response.data

    def test_view_document_editor(self, client, sample_user):
        """Test opening document editor."""
        # Login
        client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        })
        
        # Create document
        doc_response = client.post('/document/create', json={
            'title': 'Test Document'
        })
        slug = doc_response.get_json()['slug']
        
        # View editor
        response = client.get(f'/document/{slug}')
        
        assert response.status_code == 200
        assert b'Test Document' in response.data

    def test_get_document_history(self, client, app, sample_user):
        """Test retrieving document history."""
        with app.app_context():
            # Create document
            doc = Document(
                title='Test',
                slug='test-doc',
                owner_id=sample_user.id,
                content='Initial content'
            )
            db.session.add(doc)
            db.session.commit()
            
            # Login
            client.post('/login', data={
                'username': 'testuser',
                'password': 'password123'
            })
            
            # Get history
            response = client.get(f'/api/document/{doc.id}/history')
            
            assert response.status_code == 200
            data = response.get_json()
            assert 'versions' in data
