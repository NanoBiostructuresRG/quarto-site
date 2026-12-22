(() => {
  const root=document.getElementById('sip-essays-root');
  if(!root)return;
  const filter=root.querySelector('#keyword-filter');
  if(filter){
    const tag=new URLSearchParams(location.search).get('keyword');
    const entries=[...root.querySelectorAll('.essay-entry')];
    if(tag){
      filter.hidden=false;root.querySelector('#keyword-filter-name').textContent=tag;
      let shown=0;
      entries.forEach(entry=>{
        let keywords=[];try{keywords=JSON.parse(decodeURIComponent(entry.dataset.keywords||'%5B%5D'))}catch(_){}
        const match=keywords.some(k=>k.toLocaleLowerCase('es')===tag.toLocaleLowerCase('es'));
        entry.hidden=!match;if(match)shown++;
      });
      root.querySelector('#keyword-empty').hidden=shown>0;
      const noEssays=root.querySelector('.sip-no-essays:not(#keyword-empty)');
      if(noEssays)noEssays.hidden=true;
    }
  }
  const reading=root.querySelector('.essay-reading');
  if(!reading)return;
  const article=reading.querySelector('.reading-body');
  const toc=reading.querySelector('#reading-toc');
  const links=[...toc.querySelectorAll('nav a')];
  const progress=reading.querySelector('.reading-progress');
  const words=[...article.querySelectorAll('.essay-section:not(.reading-references) > p, .essay-section:not(.reading-references) h2, .reading-pull p')].map(e=>e.textContent).join(' ').trim().split(/\s+/).filter(Boolean).length;
  reading.querySelector('#read-time').textContent=Math.max(1,Math.ceil(words/220))+' min de lectura';
  let compact=null;
  function layout(){const next=root.clientWidth<=900;if(next!==compact){toc.open=!next;compact=next}}
  function update(){
    const rect=article.getBoundingClientRect();
    const distance=Math.max(1,rect.height-innerHeight*.38);
    const value=Math.round(Math.min(1,Math.max(0,(-rect.top+innerHeight*.25)/distance))*100);
    progress.style.setProperty('--progress',value+'%');progress.setAttribute('aria-valuenow',String(value));
    let active=links[0];
    for(const link of links){const section=document.getElementById(link.hash.slice(1));if(section&&section.getBoundingClientRect().top<innerHeight*.35)active=link}
    for(const link of links){if(link===active)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current')}
  }
  new ResizeObserver(()=>{layout();update()}).observe(root);
  window.addEventListener('scroll',update,{passive:true});window.addEventListener('resize',update);
  reading.querySelector('#print-essay').addEventListener('click',()=>window.print());
  reading.querySelector('#share-essay').addEventListener('click',async()=>{
    const feedback=reading.querySelector('#share-feedback');
    const url=new URL(location.href);url.hash='';url.search='';
    try{await navigator.clipboard.writeText(url.href);feedback.textContent='Enlace copiado'}
    catch(_){feedback.textContent='No se pudo copiar; utiliza la barra de direcciones.'}
  });
  document.querySelectorAll('#quarto-header .navbar-nav .nav-link').forEach(link=>{
    if(new URL(link.href,location.href).pathname.endsWith('/essays.html')){link.classList.add('active');link.setAttribute('aria-current','page')}
  });
  layout();update();
})();
