// ===== SAMCO Cloud — interactions =====
(function(){
  // Theme
  const root=document.documentElement;
  const saved=localStorage.getItem('samco-theme')||'dark';
  root.setAttribute('data-theme',saved);
  window.toggleTheme=()=>{
    const cur=root.getAttribute('data-theme');
    const next=cur==='dark'?'light':'dark';
    root.setAttribute('data-theme',next);
    localStorage.setItem('samco-theme',next);
    syncThemeIcon();
  };
  function syncThemeIcon(){
    const b=document.getElementById('themeBtn'); if(!b)return;
    const dark=root.getAttribute('data-theme')==='dark';
    b.innerHTML=dark
      ?'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
      :'<svg viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>';
  }

  // Modal
  window.openModal=id=>{const m=document.getElementById(id);if(m)m.classList.add('open');};
  window.closeModal=id=>{const m=document.getElementById(id);if(m)m.classList.remove('open');};
  document.addEventListener('click',e=>{
    if(e.target.classList.contains('veil'))e.target.closest('.modal').classList.remove('open');
  });
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape')document.querySelectorAll('.modal.open').forEach(m=>m.classList.remove('open'));
  });

  // Toast (auto from flash messages)
  window.toast=(msg,type='ok')=>{
    const box=document.getElementById('toasts'); if(!box)return;
    const t=document.createElement('div'); t.className='toast '+type;
    t.innerHTML='<svg viewBox="0 0 24 24" style="width:18px;height:18px;stroke:currentColor;fill:none"><path d="M20 6 9 17l-5-5"/></svg><span>'+msg+'</span>';
    box.appendChild(t); setTimeout(()=>{t.style.opacity='0';t.style.transform='translateX(20px)';setTimeout(()=>t.remove(),250);},2800);
  };

  // Live table search
  document.addEventListener('input',e=>{
    if(e.target.matches('[data-search]')){
      const q=e.target.value.toLowerCase();
      document.querySelectorAll('[data-searchable] tbody tr').forEach(r=>{
        r.style.display=r.textContent.toLowerCase().includes(q)?'':'none';
      });
    }
  });

  // Confirm delete
  window.confirmDel=(name,action)=>{
    if(confirm('Delete "'+name+'"? This cannot be undone.')){
      const f=document.createElement('form');f.method='post';f.action=action;
      document.body.appendChild(f);f.submit();
    }
  };

  document.addEventListener('DOMContentLoaded',syncThemeIcon);
})();
