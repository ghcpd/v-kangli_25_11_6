"""Test fixtures and configuration."""
import pytest
import os
import tempfile
from app import create_app, db
from app.models import User
from config.config import TestingConfig


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app(TestingConfig.__dict__)
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def socketio_client(app):
    """Create WebSocket test client."""
    from flask_socketio import SocketIOTestClient
    return SocketIOTestClient(app, socketio)


@pytest.fixture
def auth_headers(client):
    """Create authenticated user and return login info."""
    # Register user
    client.post('/register', data={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    })
    
    # Login
    response = client.post('/login', data={
        'username': 'testuser',
        'password': 'password123'
    }, follow_redirects=True)
    
    return client


@pytest.fixture
def sample_user(app):
    """Create a sample user."""
    with app.app_context():
        user = User(username='testuser', email='test@example.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        return user
