const input=document.getElementById('url');
const button=document.getElementById('go');
const status=document.getElementById('status');
button.addEventListener('click', async()=>{
  const url=input.value.trim();
  if(!url){status.textContent='Сначала вставь ссылку на Instagram.';input.focus();return;}
  button.disabled=true;button.textContent='ОБРАБАТЫВАЕМ...';status.textContent='Проверяем ссылку и готовим файл. Это может занять некоторое время.';
  try{
    const response=await fetch('/api/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});
    const data=await response.json();
    if(!response.ok) throw new Error(data.error||'Не удалось обработать ссылку.');
    status.innerHTML='Готово! <a href="'+data.download_url+'">Нажми здесь, чтобы скачать видео ↓</a>';
  }catch(e){status.textContent=e.message;}
  finally{button.disabled=false;button.innerHTML='<span class="btn-icon">↓</span> СКАЧАТЬ ВИДЕО';}
});
input.addEventListener('keydown',e=>{if(e.key==='Enter')button.click();});
