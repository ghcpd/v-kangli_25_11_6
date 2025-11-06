"""Tests for authentication functionality."""
import pytest


class TestAuthentication:
    """Test user authentication."""

    def test_register_user(self, client):
        """Test user registration."""
        response = client.post('/register', data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Registration successful' in response.data

    def test_register_duplicate_username(self, client, sample_user):
        """Test registration with duplicate username."""
        response = client.post('/register', data={
            'username': 'testuser',
            'email': 'another@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        
        assert b'Username already exists' in response.data

    def test_register_password_mismatch(self, client):
        """Test registration with mismatched passwords."""
        response = client.post('/register', data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123',
            'confirm_password': 'password456'
        }, follow_redirects=True)
        
        assert b'Passwords do not match' in response.data

    def test_login_user(self, client, sample_user):
        """Test user login."""
        response = client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'My Documents' in response.data

    def test_login_invalid_credentials(self, client, sample_user):
        """Test login with invalid credentials."""
        response = client.post('/login', data={
            'username': 'testuser',
            'password': 'wrongpassword'
        }, follow_redirects=True)
        
        assert b'Invalid username or password' in response.data

    def test_logout_user(self, client, sample_user):
        """Test user logout."""
        # Login first
        client.post('/login', data={
            'username': 'testuser',
            'password': 'password123'
        })
        
        # Logout
        response = client.get('/logout', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Login' in response.data

    def test_protected_route_redirect(self, client):
        """Test that protected routes redirect to login."""
        response = client.get('/', follow_redirects=False)
        
        assert response.status_code == 302
        assert '/login' in response.location
