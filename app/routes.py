"""Route handlers for authentication and document management."""
from flask import Blueprint, render_template, redirect, url_for, request, jsonify, flash
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, Document, DocumentVersion, EditLog
import json
import os
from datetime import datetime
from slugify import slugify

auth_bp = Blueprint('auth', __name__)
editor_bp = Blueprint('editor', __name__)


# ==================== Authentication Routes ====================

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration."""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'error')
            return redirect(url_for('auth.register'))
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists.', 'error')
            return redirect(url_for('auth.register'))
        
        # Create user
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('editor.dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout."""
    logout_user()
    return redirect(url_for('auth.login'))


# ==================== Editor Routes ====================

@editor_bp.route('/', methods=['GET'])
@login_required
def dashboard():
    """Display user's documents."""
    documents = Document.query.filter_by(owner_id=current_user.id).all()
    return render_template('dashboard.html', documents=documents)


@editor_bp.route('/document/create', methods=['POST'])
@login_required
def create_document():
    """Create a new document."""
    data = request.get_json()
    title = data.get('title', 'Untitled Document')
    
    slug = slugify(title)
    # Ensure unique slug
    counter = 1
    original_slug = slug
    while Document.query.filter_by(slug=slug).first():
        slug = f"{original_slug}-{counter}"
        counter += 1
    
    doc = Document(title=title, slug=slug, owner_id=current_user.id, content='')
    db.session.add(doc)
    db.session.commit()
    
    # Initialize JSONL log
    _initialize_document_log(doc.id)
    
    return jsonify({'id': doc.id, 'slug': doc.slug, 'title': doc.title})


@editor_bp.route('/document/<slug>', methods=['GET'])
@login_required
def editor(slug):
    """Display editor for a document."""
    doc = Document.query.filter_by(slug=slug).first_or_404()
    
    # Load content from JSONL if not in DB
    if not doc.content:
        doc.content = _load_document_content(doc.id)
    
    versions = DocumentVersion.query.filter_by(document_id=doc.id).order_by(
        DocumentVersion.version_number.desc()
    ).limit(10).all()
    
    return render_template('editor.html', document=doc, versions=versions)


@editor_bp.route('/api/document/<int:doc_id>/history', methods=['GET'])
@login_required
def get_document_history(doc_id):
    """Get document version history."""
    doc = Document.query.get_or_404(doc_id)
    
    # Check permission (owner only for now; can be extended for sharing)
    if doc.owner_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    versions = DocumentVersion.query.filter_by(document_id=doc_id).order_by(
        DocumentVersion.version_number.desc()
    ).limit(10).all()
    
    return jsonify({
        'versions': [{
            'version_number': v.version_number,
            'editor': v.editor.username,
            'timestamp': v.created_at.isoformat(),
            'diff_summary': v.diff_summary,
        } for v in versions]
    })


@editor_bp.route('/api/document/<int:doc_id>/content', methods=['GET'])
@login_required
def get_document_content(doc_id):
    """Get document content."""
    doc = Document.query.get_or_404(doc_id)
    
    # Reload from JSONL
    content = _load_document_content(doc_id)
    
    return jsonify({'content': content})


# ==================== Helper Functions ====================

def _initialize_document_log(doc_id):
    """Initialize JSONL log file for a document."""
    log_dir = 'data'
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f'document_{doc_id}_edits.jsonl')
    if not os.path.exists(log_file):
        with open(log_file, 'w') as f:
            pass  # Create empty file


def _load_document_content(doc_id):
    """Load document content by replaying JSONL edits."""
    log_file = os.path.join('data', f'document_{doc_id}_edits.jsonl')
    
    content = ''
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    content = record.get('content', content)
    
    return content


def _append_edit_log(doc_id, user_id, content):
    """Append edit to JSONL log."""
    log_dir = 'data'
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f'document_{doc_id}_edits.jsonl')
    
    edit_record = {
        'user_id': user_id,
        'content': content,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    with open(log_file, 'a') as f:
        f.write(json.dumps(edit_record) + '\n')
