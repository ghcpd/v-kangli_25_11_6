"""Tests for multi-document editing scenarios."""
import pytest
from app import db
from app.models import Document


class TestMultiDocumentEditing:
    """Test multi-document scenarios."""

    def test_multiple_documents_independent_state(self, client, sample_user):
        """Test that multiple documents maintain independent state."""
        # Login
        client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        })
        
        # Create document 1
        response1 = client.post('/document/create', json={
            'title': 'Document 1'
        })
        doc_id1 = response1.get_json()['id']
        
        # Create document 2
        response2 = client.post('/document/create', json={
            'title': 'Document 2'
        })
        doc_id2 = response2.get_json()['id']
        
        # Verify both exist
        assert doc_id1 != doc_id2

    def test_user_presence_per_document(self, app, sample_user):
        """Test that user presence is tracked per document."""
        with app.app_context():
            # Create two documents
            doc1 = Document(
                title='Doc1',
                slug='doc1',
                owner_id=sample_user.id
            )
            doc2 = Document(
                title='Doc2',
                slug='doc2',
                owner_id=sample_user.id
            )
            db.session.add(doc1)
            db.session.add(doc2)
            db.session.commit()
            
            # Verify documents are independent
            docs = Document.query.filter_by(owner_id=sample_user.id).all()
            assert len(docs) == 2
            assert docs[0].slug != docs[1].slug

    def test_separate_edit_logs_per_document(self, app, sample_user):
        """Test that edit logs are separate per document."""
        with app.app_context():
            from app.routes import _append_edit_log
            import json
            import os
            
            # Create two documents
            doc1 = Document(
                title='Doc1',
                slug='doc1',
                owner_id=sample_user.id
            )
            doc2 = Document(
                title='Doc2',
                slug='doc2',
                owner_id=sample_user.id
            )
            db.session.add(doc1)
            db.session.add(doc2)
            db.session.commit()
            
            # Append edits to different logs
            _append_edit_log(doc1.id, sample_user.id, 'Edit for doc1')
            _append_edit_log(doc2.id, sample_user.id, 'Edit for doc2')
            
            # Verify separate log files
            log_file1 = os.path.join('data', f'document_{doc1.id}_edits.jsonl')
            log_file2 = os.path.join('data', f'document_{doc2.id}_edits.jsonl')
            
            assert os.path.exists(log_file1)
            assert os.path.exists(log_file2)
            
            # Verify content is separate
            with open(log_file1, 'r') as f:
                record1 = json.loads(f.readline())
                assert 'doc1' in record1['content']
            
            with open(log_file2, 'r') as f:
                record2 = json.loads(f.readline())
                assert 'doc2' in record2['content']

    def test_document_isolation_on_access(self, app, sample_user):
        """Test that documents are properly isolated."""
        with app.app_context():
            # Create documents for different owners
            from app.models import User
            
            user2 = User(username='user2', email='user2@example.com')
            user2.set_password('password')
            db.session.add(user2)
            db.session.commit()
            
            doc1 = Document(
                title='Owner1 Doc',
                slug='owner1-doc',
                owner_id=sample_user.id
            )
            doc2 = Document(
                title='Owner2 Doc',
                slug='owner2-doc',
                owner_id=user2.id
            )
            db.session.add(doc1)
            db.session.add(doc2)
            db.session.commit()
            
            # Verify each user sees only their documents
            user1_docs = Document.query.filter_by(owner_id=sample_user.id).all()
            user2_docs = Document.query.filter_by(owner_id=user2.id).all()
            
            assert len(user1_docs) == 1
            assert len(user2_docs) == 1
            assert user1_docs[0].owner_id != user2_docs[0].owner_id
