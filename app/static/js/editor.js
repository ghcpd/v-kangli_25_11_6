/**
 * Editor Client-Side Script
 * Handles real-time collaboration, debouncing, and conflict visualization
 */

let socket = null;
let currentDocId = null;
let currentDocSlug = null;
let debounceTimer = null;
const DEBOUNCE_DELAY = 400; // 400ms debounce

function initializeEditor(docId, docSlug) {
    currentDocId = docId;
    currentDocSlug = docSlug;

    // Initialize SocketIO
    socket = io();

    // Setup event listeners
    setupSocketEvents();
    setupEditorEvents();
    setupHistoryPanel();

    // Join document on load
    socket.emit('join_document', { doc_id: docId });

    // Leave document on unload
    window.addEventListener('beforeunload', () => {
        socket.emit('leave_document', { doc_id: docId });
    });
}

function setupSocketEvents() {
    socket.on('connect', () => {
        console.log('Connected to server');
    });

    socket.on('user_presence_update', (data) => {
        if (data.doc_id === currentDocId) {
            document.getElementById('userCount').textContent = data.user_count;
            console.log(`Users in document: ${data.users.join(', ')}`);
        }
    });

    socket.on('content_update', (data) => {
        if (data.doc_id === currentDocId) {
            const editor = document.getElementById('editor');
            const cursorPos = editor.selectionStart;
            editor.value = data.content;
            // Restore approximate cursor position
            editor.setSelectionRange(cursorPos, cursorPos);
            console.log(`Content updated by ${data.user}`);
        }
    });

    socket.on('edit_flushed', (data) => {
        if (data.doc_id === currentDocId) {
            console.log(`Edit flushed by ${data.user} (v${data.version})`);
        }
    });

    socket.on('conflict_detected', (data) => {
        if (data.doc_id === currentDocId) {
            showConflictWarning(data);
        }
    });

    socket.on('error', (data) => {
        console.error('Socket error:', data.message);
    });
}

function setupEditorEvents() {
    const editor = document.getElementById('editor');

    editor.addEventListener('input', (e) => {
        // Cancel previous debounce timer
        if (debounceTimer) {
            clearTimeout(debounceTimer);
        }

        // Send edit immediately for real-time feedback
        const content = e.target.value;
        const cursorPos = e.target.selectionStart;

        socket.emit('edit_document', {
            doc_id: currentDocId,
            content: content,
            cursor_pos: cursorPos
        });

        // Debounce flush (400ms)
        debounceTimer = setTimeout(() => {
            socket.emit('flush_edit', {
                doc_id: currentDocId
            });
            console.log('Edit flushed after debounce');
        }, DEBOUNCE_DELAY);
    });

    // Manual save on Ctrl+S or Cmd+S
    editor.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 's') {
            e.preventDefault();
            if (debounceTimer) {
                clearTimeout(debounceTimer);
            }
            socket.emit('flush_edit', { doc_id: currentDocId });
            console.log('Manual save triggered');
        }
    });
}

function setupHistoryPanel() {
    const historyBtn = document.getElementById('historyBtn');
    const closeHistoryBtn = document.getElementById('closeHistoryBtn');
    const historyPanel = document.getElementById('historyPanel');

    historyBtn.addEventListener('click', async () => {
        historyPanel.classList.remove('hidden');
        await loadHistory();
    });

    closeHistoryBtn.addEventListener('click', () => {
        historyPanel.classList.add('hidden');
    });
}

async function loadHistory() {
    try {
        const response = await fetch(`/api/document/${currentDocId}/history`);
        const data = await response.json();

        const historyList = document.getElementById('historyList');
        historyList.innerHTML = '';

        if (data.versions && data.versions.length > 0) {
            data.versions.forEach((version) => {
                const historyItem = document.createElement('div');
                historyItem.className = 'history-item';
                historyItem.innerHTML = `
                    <div class="history-item-version">Version ${version.version_number}</div>
                    <div class="history-item-user">Edited by ${version.editor}</div>
                    <div class="history-item-time">${formatTime(version.timestamp)}</div>
                    <div class="history-item-diff">${version.diff_summary || 'No details'}</div>
                `;
                historyList.appendChild(historyItem);
            });
        } else {
            historyList.innerHTML = '<p>No version history available.</p>';
        }
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

function showConflictWarning(data) {
    const conflictWarning = document.getElementById('conflictWarning');
    const conflictMsg = document.getElementById('conflictMsg');

    const users = data.conflicts.map(c => c.user).join(', ');
    conflictMsg.textContent = data.message + ` (${users})`;
    conflictWarning.classList.remove('hidden');

    // Highlight the textarea in red
    const editor = document.getElementById('editor');
    editor.style.borderColor = '#e74c3c';
    editor.style.boxShadow = '0 0 0 2px rgba(231, 76, 60, 0.2)';

    // Clear warning after 5 seconds
    setTimeout(() => {
        conflictWarning.classList.add('hidden');
        editor.style.borderColor = '#ddd';
        editor.style.boxShadow = 'none';
    }, 5000);

    console.warn('Conflict detected:', data);
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}
