document.addEventListener('DOMContentLoaded', function() {
    const createBtn = document.getElementById('create-doc-btn');
    const documentsList = document.getElementById('documents-list');
    
    // Load documents
    loadDocuments();
    
    // Create new document
    createBtn.addEventListener('click', async function() {
        try {
            const response = await fetch('/api/documents', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            if (response.ok) {
                const data = await response.json();
                window.location.href = `/editor/${data.document_id}`;
            } else {
                alert('Failed to create document');
            }
        } catch (error) {
            console.error('Error creating document:', error);
            alert('Error creating document');
        }
    });
    
    async function loadDocuments() {
        try {
            const response = await fetch('/api/documents');
            if (response.ok) {
                const documents = await response.json();
                displayDocuments(documents);
            } else {
                documentsList.innerHTML = '<p class="loading">Error loading documents</p>';
            }
        } catch (error) {
            console.error('Error loading documents:', error);
            documentsList.innerHTML = '<p class="loading">Error loading documents</p>';
        }
    }
    
    function displayDocuments(documents) {
        if (documents.length === 0) {
            documentsList.innerHTML = '<p class="loading">No documents yet. Create one to get started!</p>';
            return;
        }
        
        documentsList.innerHTML = documents.map(doc => `
            <div class="document-card" onclick="window.location.href='/editor/${doc.id}'">
                <h3>Document</h3>
                <p>${doc.content_preview || '(Empty document)'}</p>
                <span class="doc-id">ID: ${doc.id}</span>
            </div>
        `).join('');
    }
});

