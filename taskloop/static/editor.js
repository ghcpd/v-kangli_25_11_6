(function(){
  const socket = io();
  const editor = document.getElementById('editor');
  const presence = document.getElementById('presence');
  const conflictInfo = document.getElementById('conflictInfo');
  const conflictLines = document.getElementById('conflictLines');
  const historyBtn = document.getElementById('historyBtn');
  const historyList = document.getElementById('historyList');

  const docId = window.DOC_ID || 'unknown';
  const username = window.CURRENT_USER || 'anonymous';

  socket.on('connect', () => {
    socket.emit('join', {doc_id: docId, username});
  });

  socket.on('presence', (data) => {
    presence.textContent = data.count || 0;
  });

  let debounceTimer = null;
  function sendUpdate(){
    const content = editor.value;
    const summary = content.slice(0, 100);
    socket.emit('edit', {doc_id: docId, content: content, username: username, summary});
  }

  editor.addEventListener('input', () => {
    if(debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      sendUpdate();
    }, 400);
  });

  socket.on('update', (data) => {
    console.log('Remote update from', data.user, data.timestamp);
    // LWW: apply the latest authoritative content
    const oldPos = editor.selectionStart;
    editor.value = data.content;
    try{
      editor.selectionStart = editor.selectionEnd = oldPos;
    }catch(e){}
  });

  socket.on('conflict', (data) => {
    console.warn('Conflict detected by server for lines', data.lines, 'user', data.user);
    conflictInfo.style.display = 'block';
    conflictLines.textContent = data.lines.join(', ');
    editor.classList.add('conflictHighlight');
    setTimeout(() => {
      editor.classList.remove('conflictHighlight');
      conflictInfo.style.display = 'none';
    }, 2500);
  });

  historyBtn.addEventListener('click', async () => {
    const r = await fetch('/history/' + docId);
    const d = await r.json();
    historyList.innerHTML = '';
    d.versions.forEach(v => {
      const li = document.createElement('li');
      li.textContent = `${v.timestamp} - ${v.user}: ${v.summary || ''}`;
      historyList.appendChild(li);
    });
  });
})();
