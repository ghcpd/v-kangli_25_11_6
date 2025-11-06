(function(){
  const socket = io();
  let timeout = null;
  const debounce = 400;
  const editor = document.getElementById('editor');
  const presenceEl = document.getElementById('presence');
  socket.emit('join', {doc_id: DOC_ID});
  socket.on('document', function(data){
    editor.value = data.content;
  });
  socket.on('presence', function(data){
    presenceEl.textContent = data.count;
  });
  socket.on('update', function(data){
    // apply LWW: we accept server state
    editor.value = data.content;
  });
  socket.on('conflict', function(data){
    console.warn('Conflict detected lines:', data.lines);
    // simple highlight: split lines and mark them
    const lines = editor.value.split('\n');
    let html = lines.map((l,i)=>{
      if (data.lines.indexOf(i)!==-1) return '<div class="conflict">'+escapeHtml(l)+'</div>';
      return '<div>'+escapeHtml(l)+'</div>';
    }).join('');
    // create overlay
    let o = document.getElementById('overlay');
    if (!o){
      o = document.createElement('div'); o.id='overlay'; o.style.position='absolute'; o.style.left='10px'; o.style.top='100px'; o.style.background='rgba(255,255,255,0.9)'; o.style.border='1px solid #ccc'; o.style.padding='10px'; document.body.appendChild(o);
    }
    o.innerHTML = html;
  });
  editor.addEventListener('input', function(){
    if (timeout) clearTimeout(timeout);
    timeout = setTimeout(()=>{
      socket.emit('edit', {doc_id: DOC_ID, content: editor.value, summary: 'edited'});
    }, debounce);
  });
  window.addEventListener('beforeunload', function(){
    socket.emit('leave', {doc_id: DOC_ID});
  });
  function escapeHtml(s){ return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
})();