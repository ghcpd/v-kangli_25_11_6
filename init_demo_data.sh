#!/bin/bash
# Demo Script - Populates sample data for testing

set -e

echo "=== Task Loop Demo Data Initialization ==="

# Activate virtual environment if available
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

python3 << 'EOF'
from app import create_app, db
from app.models import User, Document, DocumentVersion, EditLog
from config.config import DevelopmentConfig
from datetime import datetime, timedelta
import json
import os

# Create app and context
app = create_app(DevelopmentConfig.__dict__)
ctx = app.app_context()
ctx.push()

# Create tables
db.create_all()

# Clear existing data (optional)
# db.session.query(User).delete()
# db.session.query(Document).delete()
# db.session.query(DocumentVersion).delete()
# db.session.query(EditLog).delete()

# Create sample users
print("Creating sample users...")
alice = User(username='alice', email='alice@example.com')
alice.set_password('password123')

bob = User(username='bob', email='bob@example.com')
bob.set_password('password123')

charlie = User(username='charlie', email='charlie@example.com')
charlie.set_password('password123')

db.session.add_all([alice, bob, charlie])
db.session.commit()

# Create sample documents
print("Creating sample documents...")
doc1 = Document(
    title='Project Proposal',
    slug='project-proposal',
    owner_id=alice.id,
    content='# Project Proposal\n\nThis is a collaborative project for building a real-time document editor.\n\n## Goals\n1. Real-time collaboration\n2. Version control\n3. Conflict resolution\n'
)

doc2 = Document(
    title='Meeting Notes',
    slug='meeting-notes',
    owner_id=bob.id,
    content='# Meeting Notes - November 6, 2025\n\n## Attendees\n- Alice\n- Bob\n- Charlie\n\n## Agenda\n- Project review\n- Timeline discussion\n- Q&A\n'
)

doc3 = Document(
    title='Shared Document',
    slug='shared-document',
    owner_id=charlie.id,
    content='# Shared Document\n\nThis document is being edited by multiple users to demonstrate real-time collaboration.\n'
)

db.session.add_all([doc1, doc2, doc3])
db.session.commit()

# Create version history
print("Creating version history...")
versions = [
    DocumentVersion(
        document_id=doc1.id,
        version_number=1,
        content='# Project Proposal',
        editor_id=alice.id,
        diff_summary='Created document'
    ),
    DocumentVersion(
        document_id=doc1.id,
        version_number=2,
        content='# Project Proposal\n\nThis is a collaborative project.',
        editor_id=alice.id,
        diff_summary='Added description'
    ),
    DocumentVersion(
        document_id=doc1.id,
        version_number=3,
        content='# Project Proposal\n\nThis is a collaborative project for building a real-time document editor.',
        editor_id=bob.id,
        diff_summary='Expanded scope'
    ),
]

db.session.add_all(versions)
db.session.commit()

# Create edit logs
print("Creating edit logs...")
for i in range(5):
    edit = EditLog(
        document_id=doc1.id,
        editor_id=alice.id if i % 2 == 0 else bob.id,
        content=f'Version {i+1} content'
    )
    db.session.add(edit)

db.session.commit()

# Create JSONL logs
print("Creating JSONL logs...")
os.makedirs('data', exist_ok=True)

for doc in [doc1, doc2, doc3]:
    log_file = os.path.join('data', f'document_{doc.id}_edits.jsonl')
    with open(log_file, 'w') as f:
        # Write initial version
        record1 = {
            'user_id': doc.owner_id,
            'content': 'Initial content',
            'timestamp': (datetime.utcnow() - timedelta(hours=2)).isoformat()
        }
        f.write(json.dumps(record1) + '\n')
        
        # Write updated version
        record2 = {
            'user_id': doc.owner_id,
            'content': doc.content,
            'timestamp': datetime.utcnow().isoformat()
        }
        f.write(json.dumps(record2) + '\n')

print("\n✓ Demo data initialization complete!")
print("\n=== Demo Credentials ===")
print("User 1: alice / password123")
print("User 2: bob / password123")
print("User 3: charlie / password123")
print("\n=== Demo Documents ===")
print("1. Project Proposal (owned by alice)")
print("2. Meeting Notes (owned by bob)")
print("3. Shared Document (owned by charlie)")
print("\nVisit http://localhost:5000 to get started!")

ctx.pop()
EOF

echo ""
echo "=== Demo Data Ready ==="
