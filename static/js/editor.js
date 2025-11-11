// Editor JavaScript with debounce and real-time collaboration
const editor = document.getElementById('editor');
const presenceCount = document.getElementById('presence-count');
const conflictWarning = document.getElementById('conflict-warning');
const historyBtn = document.getElementById('history-btn');

let socket;
let debounceTimer;
const DEBOUNCE_DELAY = 400; // 400ms debounce
let conflictLines = new Set();

// Initialize Socket.IO connection
function initSocket() {
    socket = io();
    
    socket.on('connect', function() {
        console.log('Connected to server');
        socket.emit('join_document', { document_id: DOCUMENT_ID });
    });
    
    socket.on('document_content', function(data) {
        if (editor.value !== data.content) {
            editor.value = data.content;
        }
    });
    
    socket.on('document_update', function(data) {
        // Update editor content from other users
        if (editor.value !== data.content) {
            editor.value = data.content;
            clearConflictHighlights();
        }
    });
    
    socket.on('presence_update', function(data) {
        presenceCount.textContent = data.count;
    });
    
    socket.on('conflict_detected', function(data) {
        console.warn('Conflict detected:', data);
        conflictLines = new Set(data.conflict_lines);
        highlightConflicts();
        showConflictWarning();
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
    });
}

// Debounced function to send edits
function sendEdit() {
    const content = editor.value;
    
    socket.emit('document_edit', {
        document_id: DOCUMENT_ID,
        content: content
    });
}

// Handle editor input with debounce
editor.addEventListener('input', function() {
    clearTimeout(debounceTimer);
    
    debounceTimer = setTimeout(function() {
        sendEdit();
    }, DEBOUNCE_DELAY);
});

// Handle page unload
window.addEventListener('beforeunload', function() {
    if (socket) {
        socket.emit('leave_document', { document_id: DOCUMENT_ID });
    }
});

// Conflict visualization
function highlightConflicts() {
    const lines = editor.value.split('\n');
    const textarea = editor;
    
    // Clear previous highlights
    clearConflictHighlights();
    
    // Note: Textarea doesn't support per-line styling easily
    // We'll use a visual indicator instead
    conflictLines.forEach(lineIndex => {
        if (lineIndex >= 0 && lineIndex < lines.length) {
            // Add visual indicator via CSS class
            textarea.classList.add('conflict-line');
        }
    });
}

function clearConflictHighlights() {
    editor.classList.remove('conflict-line');
}

function showConflictWarning() {
    conflictWarning.style.display = 'block';
    setTimeout(function() {
        conflictWarning.style.display = 'none';
    }, 5000);
}

// Version History
historyBtn.addEventListener('click', function() {
    loadVersionHistory();
    document.getElementById('history-modal').style.display = 'flex';
});

function closeHistoryModal() {
    document.getElementById('history-modal').style.display = 'none';
}

async function loadVersionHistory() {
    const versionsList = document.getElementById('versions-list');
    versionsList.innerHTML = '<p class="loading">Loading versions...</p>';
    
    try {
        const response = await fetch(`/api/documents/${DOCUMENT_ID}/versions`);
        if (response.ok) {
            const versions = await response.json();
            displayVersions(versions);
        } else {
            versionsList.innerHTML = '<p class="loading">Error loading versions</p>';
        }
    } catch (error) {
        console.error('Error loading versions:', error);
        versionsList.innerHTML = '<p class="loading">Error loading versions</p>';
    }
}

function displayVersions(versions) {
    const versionsList = document.getElementById('versions-list');
    
    if (versions.length === 0) {
        versionsList.innerHTML = '<p class="loading">No version history yet</p>';
        return;
    }
    
    // Sort by timestamp (newest first)
    versions.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    versionsList.innerHTML = versions.map((version, index) => {
        const date = new Date(version.timestamp);
        const dateStr = date.toLocaleString();
        
        return `
            <div class="version-item">
                <h4>Version ${versions.length - index}</h4>
                <div class="version-meta">
                    <strong>${version.username || version.user_id}</strong> • ${dateStr}
                </div>
                <div class="version-summary">${version.summary || 'Content updated'}</div>
                <div class="version-content">${escapeHtml(version.content || '')}</div>
            </div>
        `;
    }).join('');
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Close modal when clicking outside
document.getElementById('history-modal').addEventListener('click', function(e) {
    if (e.target === this) {
        closeHistoryModal();
    }
});

// Initialize
initSocket();

