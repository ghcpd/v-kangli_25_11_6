// Minimal client script for Task Loop
const socket = io();
const docId = window.__DOC_ID__;
let debounceTimer = null;
const DEBOUNCE_MS = 400;

function setPresence(count){
  document.getElementById('presence').textContent = count;
}

function renderVersions(versions){
  const ul = document.getElementById('versions');
  ul.innerHTML = '';
  versions.forEach(v=>{
    const li = document.createElement('li');
    li.textContent = `${v.timestamp} by ${v.editor}: ${v.summary}`;
    ul.appendChild(li);
  });
}

socket.on('connect', ()=>{
  socket.emit('join', {document_id: docId});
});

socket.on('presence', (d)=>{
  setPresence(d.count);
});

socket.on('document', (d)=>{
  if(d.document_id !== docId) return;
  document.getElementById('editor').value = d.content || '';
  renderVersions(d.versions || []);
});

socket.on('document_update', (d)=>{
  if(d.document_id !== docId) return;
  document.getElementById('editor').value = d.content || '';
});

socket.on('conflict', (d)=>{
  if(d.document_id !== docId) return;
  console.warn('Conflict detected on lines:', d.lines, 'by', d.editor);
  // highlight lines
  const ta = document.getElementById('editor');
  const lines = ta.value.split('\n');
  d.lines.forEach(i=>{
    if(i < lines.length){
      lines[i] = '<<<CONFLICT>>>' + lines[i];
    }
  });
  ta.value = lines.join('\n');
});

document.getElementById('editor').addEventListener('input', ()=>{
  if(debounceTimer) clearTimeout(debounceTimer);
  debounceTimer = setTimeout(()=>{
    const content = document.getElementById('editor').value;
    socket.emit('edit', {document_id: docId, content: content});
  }, DEBOUNCE_MS);
});

document.getElementById('save').addEventListener('click', ()=>{
  const summary = document.getElementById('summary').value || '';
  const content = document.getElementById('editor').value;
  socket.emit('edit', {document_id: docId, content: content, summary: summary});
});

window.addEventListener('beforeunload', ()=>{
  socket.emit('leave', {document_id: docId});
});
