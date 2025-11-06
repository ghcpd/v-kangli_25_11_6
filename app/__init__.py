"""Flask application factory."""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_socketio import SocketIO

db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO(cors_allowed_origins="*")


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    
    # Default configuration
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///task_loop.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Override with provided config
    if config:
        app.config.update(config)
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    
    # Register blueprints
    from app.routes import auth_bp, editor_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(editor_bp)
    
    # Register SocketIO events
    from app.events import register_socket_events
    register_socket_events(socketio)
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    return app
