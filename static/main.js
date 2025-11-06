// Basic client-side logic for Task Loop
(function(){
  if (window.location.pathname.startsWith('/document/')) {
    const socket = io();
    const editor = document.getElementById('editor');
    const saveBtn = document.getElementById('save_btn');
    const userCountEl = document.getElementById('user_count');
    const historyEl = document.getElementById('history');

    let lastContent = editor.value;
    let debounceTimer = null;

    function computeLineDiffs(oldText, newText) {
      const oldLines = oldText.split('\n');
      const newLines = newText.split('\n');
      let start = 0;
      while (start < oldLines.length && start < newLines.length && oldLines[start] === newLines[start]) start++;
      let endOld = oldLines.length - 1;
      let endNew = newLines.length - 1;
      while (endOld >= start && endNew >= start && oldLines[endOld] === newLines[endNew]) {
        endOld--; endNew--;
      }
      if (start > endOld && start > endNew) {
        return [0,0]; // no change
      }
      return [start, Math.max(endOld, start)];
    }

    function updateHistoryUI(){
      fetch('/api/history/' + DOC_ID)
        .then(r=>r.json())
        .then(data => {
          historyEl.innerHTML = '';
          data.slice().reverse().forEach(v => {
            const li = document.createElement('li');
            li.textContent = new Date(v.timestamp*1000).toISOString() + ' - ' + v.user + ' - ' + (v.summary || 'edit');
            historyEl.appendChild(li);
          });
        });
    }

    function sendEdit(summary=''){
      const content = editor.value;
      const lines_changed = computeLineDiffs(lastContent, content);
      const payload = {
        doc_id: DOC_ID,
        content: content,
        summary: summary || 'Edit',
        lines_changed: lines_changed,
        timestamp: Date.now()/1000
      };
      socket.emit('edit', payload);
      lastContent = content;
    }

    editor.addEventListener('input', function(){
      // debounce sending edits
      if (debounceTimer) clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function(){
        sendEdit('Auto-save');
        updateHistoryUI();
      }, 400);
    });

    // also handle paste
    editor.addEventListener('paste', function(){
      if (debounceTimer) clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function(){
        sendEdit('Paste');
        updateHistoryUI();
      }, 400);
    });

    saveBtn.addEventListener('click', function(){
      if (debounceTimer) clearTimeout(debounceTimer);
      sendEdit('Manual save');
      updateHistoryUI();
    });

    socket.on('connect', function(){
      socket.emit('join', {doc_id: DOC_ID});
      updateHistoryUI();
    });

    window.addEventListener('beforeunload', function(){
      socket.emit('leave', {doc_id: DOC_ID});
    });

    socket.on('presence', function(data){
      userCountEl.textContent = data.count;
    });

    socket.on('update', function(data){
      // LWW: update content with latest
      lastContent = data.content;
      // avoid resetting cursor position for simplicity; update value
      editor.value = data.content;
      console.log('Update from', data.user);
      updateHistoryUI();
    });

    socket.on('conflict', function(data){
      console.warn('Conflict on lines', data.start, data.end);
      highlight_conflict(data.start, data.end);
    });

    function highlight_conflict(start, end) {
      // naive highlight by selecting range (best-effort)
      const lines = editor.value.split('\n');
      let posStart = 0;
      for (let i=0;i<start;i++) posStart += lines[i].length + 1;
      let posEnd = posStart;
      for (let i=start;i<=end && i<lines.length;i++) posEnd += lines[i].length + 1;
      // create a temporary selection
      editor.focus();
      if (editor.setSelectionRange) {
        editor.setSelectionRange(posStart, posEnd);
      }
      // briefly change background
      editor.style.backgroundColor = '#fff7e0';
      setTimeout(()=>{
        editor.style.backgroundColor = '';
      }, 1200);
    }
  }
})();
