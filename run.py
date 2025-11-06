"""Main entry point for Task Loop application."""
from app import create_app, socketio
from config.config import DevelopmentConfig

if __name__ == '__main__':
    app = create_app(DevelopmentConfig.__dict__)
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
