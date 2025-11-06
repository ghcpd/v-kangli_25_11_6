"""WebSocket event handlers for real-time collaboration."""
from flask_socketio import emit, join_room, leave_room, rooms
from flask_login import current_user
from app import db, socketio
from app.models import Document, DocumentVersion, EditLog, User
from datetime import datetime
import json
import os
from collections import defaultdict

# Track connected users per document
document_users = defaultdict(set)
# Track debounced updates
pending_updates = {}
# Track recent edits for conflict detection
recent_edits = defaultdict(list)

CONFLICT_TIME_WINDOW = 2  # seconds


def register_socket_events(socketio):
    """Register all SocketIO event handlers."""
    
    @socketio.on('connect')
    def handle_connect():
        """Handle client connection."""
        if current_user.is_authenticated:
            emit('connected', {'data': f'{current_user.username} connected'})
        else:
            return False
    
    
    @socketio.on('join_document')
    def handle_join_document(data):
        """Handle user joining a document."""
        doc_id = data.get('doc_id')
        
        if not doc_id or not current_user.is_authenticated:
            emit('error', {'message': 'Invalid document or not authenticated'})
            return
        
        doc = Document.query.get(doc_id)
        if not doc:
            emit('error', {'message': 'Document not found'})
            return
        
        # Join SocketIO room
        room = f'document_{doc_id}'
        join_room(room)
        
        # Track user
        document_users[doc_id].add(current_user.id)
        
        # Broadcast user count
        user_count = len(document_users[doc_id])
        emit('user_presence_update', {
            'doc_id': doc_id,
            'user_count': user_count,
            'users': [User.query.get(uid).username for uid in document_users[doc_id]]
        }, room=room)
    
    
    @socketio.on('leave_document')
    def handle_leave_document(data):
        """Handle user leaving a document."""
        doc_id = data.get('doc_id')
        
        if doc_id and current_user.is_authenticated:
            room = f'document_{doc_id}'
            leave_room(room)
            
            # Remove from tracking
            if current_user.id in document_users[doc_id]:
                document_users[doc_id].discard(current_user.id)
            
            # Broadcast updated user count
            user_count = len(document_users[doc_id])
            emit('user_presence_update', {
                'doc_id': doc_id,
                'user_count': user_count,
                'users': [User.query.get(uid).username for uid in document_users[doc_id] if User.query.get(uid)]
            }, room=room)
    
    
    @socketio.on('edit_document')
    def handle_edit_document(data):
        """Handle document edit with debouncing and conflict detection."""
        doc_id = data.get('doc_id')
        content = data.get('content')
        cursor_pos = data.get('cursor_pos')
        
        if not doc_id or content is None or not current_user.is_authenticated:
            emit('error', {'message': 'Invalid edit data'})
            return
        
        doc = Document.query.get(doc_id)
        if not doc:
            emit('error', {'message': 'Document not found'})
            return
        
        # Update pending edits (debounce)
        pending_updates[doc_id] = {
            'content': content,
            'user_id': current_user.id,
            'cursor_pos': cursor_pos,
            'timestamp': datetime.utcnow()
        }
        
        # Emit to all other users in real-time
        room = f'document_{doc_id}'
        emit('content_update', {
            'doc_id': doc_id,
            'content': content,
            'user': current_user.username,
            'cursor_pos': cursor_pos
        }, room=room, skip_sid=True)
    
    
    @socketio.on('flush_edit')
    def handle_flush_edit(data):
        """Flush pending edits and persist to database."""
        doc_id = data.get('doc_id')
        
        if doc_id not in pending_updates or not current_user.is_authenticated:
            return
        
        update = pending_updates.pop(doc_id)
        content = update['content']
        user_id = update['user_id']
        
        doc = Document.query.get(doc_id)
        if not doc:
            return
        
        # Last Write Wins (LWW) - accept the latest update
        old_content = doc.content
        doc.content = content
        doc.updated_at = datetime.utcnow()
        
        # Append to JSONL log
        _append_edit_log(doc_id, user_id, content)
        
        # Create version record
        version_number = DocumentVersion.query.filter_by(document_id=doc_id).count() + 1
        diff_summary = _generate_diff_summary(old_content, content)
        
        version = DocumentVersion(
            document_id=doc_id,
            version_number=version_number,
            content=content,
            editor_id=user_id,
            diff_summary=diff_summary
        )
        
        # Log edit
        edit_log = EditLog(
            document_id=doc_id,
            editor_id=user_id,
            content=content
        )
        
        # Track for conflict detection
        _track_edit(doc_id, user_id, content)
        
        # Detect conflicts
        conflicts = _detect_conflicts(doc_id, user_id)
        
        db.session.add(version)
        db.session.add(edit_log)
        db.session.commit()
        
        room = f'document_{doc_id}'
        
        # Emit final content update
        emit('edit_flushed', {
            'doc_id': doc_id,
            'content': content,
            'user': current_user.username,
            'version': version_number
        }, room=room)
        
        # Emit conflict warning if detected
        if conflicts:
            emit('conflict_detected', {
                'doc_id': doc_id,
                'conflicts': conflicts,
                'message': f'Conflict detected with {len(conflicts)} other edit(s)'
            }, room=room)
    
    
    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client disconnect."""
        if current_user.is_authenticated:
            # Clean up user from all document rooms
            for doc_id in list(document_users.keys()):
                if current_user.id in document_users[doc_id]:
                    document_users[doc_id].discard(current_user.id)
                    
                    if len(document_users[doc_id]) == 0:
                        del document_users[doc_id]
                    else:
                        room = f'document_{doc_id}'
                        emit('user_presence_update', {
                            'doc_id': doc_id,
                            'user_count': len(document_users[doc_id]),
                            'users': [User.query.get(uid).username for uid in document_users[doc_id] if User.query.get(uid)]
                        }, room=room)


# ==================== Helper Functions ====================

def _append_edit_log(doc_id, user_id, content):
    """Append edit to JSONL log file."""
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


def _generate_diff_summary(old_content, new_content):
    """Generate a short diff summary."""
    if not old_content:
        return f"Created document with {len(new_content)} chars"
    
    if not new_content:
        return "Cleared document"
    
    old_len = len(old_content)
    new_len = len(new_content)
    diff = new_len - old_len
    
    if diff > 0:
        return f"Added {diff} chars"
    elif diff < 0:
        return f"Removed {-diff} chars"
    else:
        return "Modified content"


def _track_edit(doc_id, user_id, content):
    """Track recent edits for conflict detection."""
    recent_edits[doc_id].append({
        'user_id': user_id,
        'timestamp': datetime.utcnow(),
        'content': content
    })
    
    # Keep only recent edits within time window
    cutoff = datetime.utcnow().timestamp() - CONFLICT_TIME_WINDOW
    recent_edits[doc_id] = [
        e for e in recent_edits[doc_id]
        if e['timestamp'].timestamp() > cutoff
    ]


def _detect_conflicts(doc_id, current_user_id):
    """Detect conflicts based on overlapping edits."""
    conflicts = []
    
    if doc_id not in recent_edits:
        return conflicts
    
    # Find edits from other users within time window
    for edit in recent_edits[doc_id]:
        if edit['user_id'] != current_user_id:
            editor = User.query.get(edit['user_id'])
            if editor:
                conflicts.append({
                    'user': editor.username,
                    'timestamp': edit['timestamp'].isoformat()
                })
    
    return conflicts
