# Task Loop - Architecture & Design Documentation

## System Architecture

### High-Level Overview

```
┌──────────────────────────────────────────────────────────────┐
│                    BROWSER (Client)                          │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              User Interface Layer                       │ │
│  │                                                         │ │
│  │  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐│ │
│  │  │  Editor UI  │  │ History Panel│  │ User Presence  ││ │
│  │  │  - Textarea │  │ - Versions   │  │ - Active users ││ │
│  │  │  - Toolbar  │  │ - Timestamps │  │ - User count   ││ │
│  │  └─────────────┘  └──────────────┘  └────────────────┘│ │
│  │                                                         │ │
│  │  ┌──────────────────────────────────────────────────┐ │ │
│  │  │   Client-side Logic (JavaScript)                │ │ │
│  │  │   - 400ms Debounce Timer                        │ │ │
│  │  │   - Socket.IO Event Handlers                    │ │ │
│  │  │   - Conflict Highlighting                       │ │ │
│  │  │   - History Fetching                            │ │ │
│  │  └──────────────────────────────────────────────────┘ │ │
│  │                                                         │ │
│  └────────────────────────────────────────────────────────┘ │
│                           ▲                                  │
│                           │ WebSocket (Socket.IO)            │
│                           │ HTTP (REST API)                  │
│                           ▼                                  │
└──────────────────────────────────────────────────────────────┘
                           │
                ┌──────────┴──────────┐
                │                     │
                ▼                     ▼
        ┌─────────────────┐   ┌────────────────┐
        │ WebSocket Port  │   │ HTTP Port 5000 │
        │ (Socket.IO)     │   │                │
        └────────┬────────┘   └────────┬───────┘
                │                     │
                └──────────┬──────────┘
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                 FLASK SERVER (Backend)                       │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              Application Layer                          │ │
│  │                                                         │ │
│  │  ┌──────────────────────────────────────────────────┐ │ │
│  │  │  Authentication Subsystem (Flask-Login)         │ │ │
│  │  │  - /register, /login, /logout                   │ │ │
│  │  │  - Password hashing (Werkzeug)                  │ │ │
│  │  │  - Session management                           │ │ │
│  │  └──────────────────────────────────────────────────┘ │ │
│  │                                                         │ │
│  │  ┌──────────────────────────────────────────────────┐ │ │
│  │  │  Document Management Routes                     │ │ │
│  │  │  - /document/create                             │ │ │
│  │  │  - /document/<slug>                             │ │ │
│  │  │  - /api/document/<id>/history                   │ │ │
│  │  │  - /api/document/<id>/content                   │ │ │
│  │  └──────────────────────────────────────────────────┘ │ │
│  │                                                         │ │
│  │  ┌──────────────────────────────────────────────────┐ │ │
│  │  │  WebSocket Events Handler (Flask-SocketIO)      │ │ │
│  │  │                                                  │ │ │
│  │  │  [join_document]                                │ │ │
│  │  │       ▼                                          │ │ │
│  │  │  → Add user to room                             │ │ │
│  │  │  → Track in document_users dict                │ │ │
│  │  │  → Broadcast presence update                   │ │ │
│  │  │                                                  │ │ │
│  │  │  [edit_document] - Real-time updates            │ │ │
│  │  │       ▼                                          │ │ │
│  │  │  → Store in pending_updates                     │ │ │
│  │  │  → Broadcast to room (skip sender)             │ │ │
│  │  │  → Schedule flush (400ms debounce)             │ │ │
│  │  │                                                  │ │ │
│  │  │  [flush_edit] - Persist to database             │ │ │
│  │  │       ▼                                          │ │ │
│  │  │  → Get pending update                           │ │ │
│  │  │  → LWW: Accept latest content                  │ │ │
│  │  │  → Create DocumentVersion (max 10)            │ │ │
│  │  │  → Append to JSONL log                         │ │ │
│  │  │  → Detect conflicts (2s window)               │ │ │
│  │  │  → Track edit for conflict detection          │ │ │
│  │  │  → Broadcast edit_flushed event               │ │ │
│  │  │  → Broadcast conflict_detected (if any)       │ │ │
│  │  │                                                  │ │ │
│  │  │  [leave_document]                              │ │ │
│  │  │       ▼                                          │ │ │
│  │  │  → Remove user from room                        │ │ │
│  │  │  → Broadcast updated presence                 │ │ │
│  │  │                                                  │ │ │
│  │  └──────────────────────────────────────────────────┘ │ │
│  │                                                         │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              Data Model Layer (SQLAlchemy)              │ │
│  │                                                         │ │
│  │  ┌──────────────┐  ┌───────────────┐  ┌────────────┐  │ │
│  │  │    User      │  │   Document    │  │  Version   │  │ │
│  │  │              │  │               │  │            │  │ │
│  │  │ - id         │  │ - id          │  │ - id       │  │ │
│  │  │ - username   │  │ - title       │  │ - doc_id   │  │ │
│  │  │ - email      │  │ - slug        │  │ - version# │  │ │
│  │  │ - password   │  │ - content     │  │ - content  │  │ │
│  │  │ - created_at │  │ - owner_id----┼--┼→ - editor  │  │ │
│  │  │              │  │ - created_at  │  │ - diff     │  │ │
│  │  │              │  │ - updated_at  │  │ - created  │  │ │
│  │  └──────────────┘  └───────────────┘  └────────────┘  │ │
│  │                                                         │ │
│  │  ┌────────────────────────────────────────────────┐   │ │
│  │  │           EditLog (Audit Trail)               │   │ │
│  │  │ - id, document_id, editor_id                  │   │ │
│  │  │ - content, timestamp                          │   │ │
│  │  └────────────────────────────────────────────────┘   │ │
│  │                                                         │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
└──────────────────────────────────────────────────────────────┘
                           ▼
        ┌────────────────────────────────────────┐
        │                                        │
        ▼                                        ▼
   ┌─────────────┐                    ┌──────────────────┐
   │  SQLite DB  │                    │  JSONL Files     │
   │             │                    │                  │
   │ (Primary    │                    │ data/            │
   │  storage)   │                    │ document_*_      │
   │             │                    │ edits.jsonl      │
   │ - users     │                    │ (Append-only     │
   │ - documents │                    │  audit log)      │
   │ - versions  │                    │                  │
   │ - edit_logs │                    └──────────────────┘
   │             │
   └─────────────┘
```

---

## Data Flow Diagrams

### 1. Document Editing Flow

```
User Types in Editor
        │
        ▼
Client debounce timer resets (400ms)
        │
        ▼
emit('edit_document', {content, doc_id})
        │
        ▼
Server: Handle edit_document
        │
        ├─→ Store in pending_updates
        │
        └─→ Broadcast content_update to other users
                │
                ▼
            Other users' editors update
                │
                ▼
        (Debounce timer also running on client)
        │
        ├─→ Timer expires after 400ms of inactivity
        │
        └─→ emit('flush_edit', {doc_id})
                │
                ▼
        Server: Handle flush_edit
                │
                ├─→ Get pending_updates[doc_id]
                │
                ├─→ Update Document.content (LWW)
                │
                ├─→ Create DocumentVersion
                │   (keep only last 10)
                │
                ├─→ Append to JSONL log
                │   data/document_{id}_edits.jsonl
                │
                ├─→ Track edit in recent_edits
                │   (for conflict detection)
                │
                ├─→ Check for conflicts
                │   (within 2-second window)
                │
                ├─→ Save EditLog (audit trail)
                │
                ├─→ Broadcast edit_flushed
                │
                └─→ If conflicts found:
                    Broadcast conflict_detected
                        │
                        ▼
                    Client: Show conflict warning
                    - Red border on editor
                    - Display conflicting users
                    - Auto-dismiss after 5s
```

### 2. Document Load Flow

```
User opens document editor
        │
        ▼
GET /document/<slug>
        │
        ├─→ Verify user authenticated
        │
        ├─→ Load from database
        │   Document.content may be empty
        │
        ├─→ If content empty:
        │   _load_document_content(doc_id)
        │   - Read JSONL file
        │   - Replay all edits
        │   - Return final content (LWW)
        │
        ├─→ Load last 10 DocumentVersion records
        │
        └─→ Render editor.html
                │
                ▼
        Client: initialize editor.js
                │
                ├─→ Connect Socket.IO
                │
                └─→ emit('join_document', {doc_id})
                        │
                        ▼
                Server: handle join_document
                        │
                        ├─→ Add to document_users[doc_id]
                        │
                        ├─→ Broadcast user_presence_update
                        │   {doc_id, user_count, users}
                        │
                        └─→ All users see updated count
```

### 3. Conflict Detection Flow

```
Timeline of Concurrent Edits:

User A                  User B
  │                       │
  ├─→ edits doc (t=0s)    │
  │   └→ pending          │
  │                       ├─→ edits doc (t=0.5s)
  │                       │   └→ pending
  │                       │
  ├─→ flush (t=0.4s)      │
  │   └→ Save to DB       │
  │   └→ Track edit       │
  │                       ├─→ flush (t=1.2s)
  │                       │   └→ Save to DB
  │                       │   └→ Check recent_edits
  │                       │       Found: User A edit @ t=0.4s
  │                       │       Diff = 0.8s < 2s window
  │                       │       ✓ CONFLICT DETECTED
  │                       │   └→ Broadcast conflict_detected
  │                       │       {conflicts: [{user: A, ...}]}
  │                       │
  │                       └→ Client warns User B
  │
  └─→ Client sees conflict warning for User A
```

---

## Component Interaction Matrix

| Component | Interacts With | Method | Purpose |
|-----------|----------------|--------|---------|
| Editor UI | Socket.IO | WebSocket | Real-time sync |
| Editor UI | HTTP API | REST | Load history/content |
| Socket.IO | Routes | Function calls | Access DB models |
| Routes | SQLAlchemy | ORM | Persist data |
| Events | JSONL files | File I/O | Audit trail |
| Events | Models | ORM | Create versions |
| Client debounce | Socket.IO | emit() | Batch updates |
| Conflict detector | recent_edits dict | In-memory | Track overlaps |

---

## State Management

### Server-side State

```python
# In-memory tracking (volatile on restart)
document_users = {
    1: {user_id_1, user_id_2, ...},  # Set of user IDs
    2: {user_id_3, ...},
    ...
}

pending_updates = {
    1: {'content': '...', 'user_id': 1, 'cursor_pos': 42, 'timestamp': datetime},
    ...
}

recent_edits = {
    1: [
        {'user_id': 1, 'timestamp': datetime, 'content': '...'},
        {'user_id': 2, 'timestamp': datetime, 'content': '...'},
    ],
    ...
}
```

### Client-side State

```javascript
// Local variables
let socket = null;
let currentDocId = null;
let debounceTimer = null;

// Stored in localStorage (browser)
// - Session cookie (via Flask-Login)
// - Socket.IO session ID

// Updated via Socket.IO events
// - User count
// - Document content
// - Conflict warnings
```

---

## Persistence Model

### SQLite Database (Transactional)
- **Fast reads/writes**
- **ACID properties**
- **Suitable for single-server**
- **Tables**: users, documents, document_versions, edit_logs

### JSONL Log Files (Append-only)
- **Complete audit trail**
- **Replay capability**
- **Recovery friendly**
- **Format**: One JSON object per line

### Hybrid Approach
```
Real-time updates:
    Editor → (400ms debounce) → flush_edit
                                    │
                        ┌───────────┴───────────┐
                        ▼                       ▼
                    SQLite DB             JSONL file
                    (transactional)      (append-only)
                        │                       │
                        └───────────┬───────────┘
                                    ▼
                        Combined source of truth

On server restart:
    Replay JSONL → Reconstruct state → Load into memory
```

---

## Concurrency Model - Last Write Wins (LWW)

### Implementation

```
Timeline:
T1: User A saves "Version A"
T2: User B saves "Version B"
T3: User C saves "Version C" (10 sec after T1)

Database State Evolution:
T1: content = "Version A"
T2: content = "Version B"  (overwrites A, newer timestamp)
T3: content = "Version C"  (overwrites B, newest timestamp)

Final State: "Version C" (Last Write Wins)

Conflict Detection (but doesn't prevent write):
    - Detects A & B are overlapping
    - Warns users
    - Persists C anyway
    - Data loss risk if A or B needed to be preserved
```

### Advantages
- ✅ Simple implementation
- ✅ No blocking or locks
- ✅ Fast writes
- ✅ Suitable for casual collaboration

### Disadvantages
- ❌ Can lose data in conflicts
- ❌ No automatic merging
- ❌ Requires manual conflict resolution

---

## Conflict Detection Algorithm

```python
def detect_conflicts(doc_id, current_user_id):
    """
    Compares current user's edit against recent edits
    from other users within time window.
    """
    CONFLICT_TIME_WINDOW = 2  # seconds
    
    conflicts = []
    current_time = datetime.utcnow()
    
    for edit in recent_edits[doc_id]:
        # Calculate time difference
        time_diff = (current_time - edit['timestamp']).seconds
        
        # Check if within window AND from different user
        if time_diff <= CONFLICT_TIME_WINDOW and \
           edit['user_id'] != current_user_id:
            conflicts.append({
                'user': User.query.get(edit['user_id']).username,
                'timestamp': edit['timestamp'].isoformat()
            })
    
    return conflicts
```

---

## Version History Management

```
Document Edits Over Time:

Edit 1 → DocumentVersion v1 stored
Edit 2 → DocumentVersion v2 stored
...
Edit 10 → DocumentVersion v10 stored
Edit 11 → Create DocumentVersion v11
         BUT Delete v1 (keep only last 10)
         
Query result: v2-v11 (10 most recent)

Benefits:
- Storage efficient
- Fast history queries
- Prevents unbounded growth
- Sufficient for most use cases
```

---

## Authentication & Authorization

### Authentication Flow

```
1. User Registration
   POST /register {username, email, password}
   │
   ├─→ Validate inputs
   ├─→ Hash password with Werkzeug
   ├─→ Create User record
   └─→ Redirect to /login

2. User Login
   POST /login {username, password}
   │
   ├─→ Query User by username
   ├─→ Check password hash
   ├─→ Create session (Flask-Login)
   ├─→ Set secure cookie
   └─→ Redirect to / (dashboard)

3. Protected Routes
   GET /
   │
   ├─→ Check @login_required
   ├─→ If not authenticated → Redirect /login
   └─→ If authenticated → Serve page
```

### Authorization (Document Ownership)

```
Document Access:
- Owner can view/edit
- Other users cannot access
- Future: Implement document sharing

Current Check:
if doc.owner_id != current_user.id:
    return 403 Forbidden
```

---

## Error Handling Strategy

```
Route Errors:
    400 Bad Request → Invalid input data
    401 Unauthorized → Not logged in
    403 Forbidden → No permission
    404 Not Found → Resource doesn't exist
    500 Server Error → Unexpected error

WebSocket Errors:
    - Emit 'error' event with message
    - Log to server console
    - Client displays in console or UI

Database Errors:
    - Rollback transaction
    - Log error
    - Return 500 response
    - Try recovery if possible
```

---

## Performance Considerations

### Optimization Strategies

1. **Client-side Debounce (400ms)**
   - Reduces server load
   - Batches rapid edits
   - Network efficient

2. **Database Indexing**
   - Index on username, email
   - Index on document slug
   - Faster queries

3. **Limited Version History**
   - Keep only last 10 versions
   - Prevents unbounded growth
   - Fast history queries

4. **In-memory Tracking**
   - document_users, pending_updates, recent_edits
   - Fast conflict detection
   - User presence tracking

5. **JSONL Append-only**
   - No random writes
   - Fast appends
   - Sequential I/O friendly

---

## Scalability Roadmap

### Current (Single Server)
```
User 1 ─┐
User 2 ─┤─→ Flask + SQLite + JSONL Files
User 3 ─┘

Limit: ~50 concurrent users
```

### Phase 2 (Multiple Servers)
```
User 1 ─┐
User 2 ─┤─→ Load Balancer ─→ Flask Server 1
User 3 ─┤                  ─→ Flask Server 2
User 4 ─┘                  ─→ Flask Server 3
                                    │
                            ┌───────┴───────┐
                            ▼               ▼
                        PostgreSQL      Redis (Sessions)
```

### Phase 3 (Distributed)
```
Document sharding by slug
Real-time sync via Redis pub/sub
CRDT for automatic conflict resolution
Horizontal pod autoscaling (Kubernetes)
```

---

## Testing Strategy

### Unit Tests
- Individual function testing
- Isolated components
- Mocked dependencies

### Integration Tests
- Database + ORM interaction
- Route + Model interaction
- End-to-end feature testing

### Test Coverage Areas

```
Authentication (7 tests)
├─ Registration (unique username/email)
├─ Login (valid/invalid credentials)
├─ Logout
└─ Protected routes

Documents (6 tests)
├─ Create with unique slug
├─ Dashboard display
├─ Editor access
└─ History retrieval

Collaboration (7 tests)
├─ JSONL persistence
├─ Content reconstruction
├─ Version creation
├─ LWW strategy
├─ Edit logging
├─ Conflict detection
└─ History limits

Multi-document (4 tests)
├─ Independent state
├─ Separate logs
├─ User isolation
└─ Access control
```

---

**Architecture Document Version**: 1.0  
**Last Updated**: November 6, 2025  
**Status**: Complete ✅
