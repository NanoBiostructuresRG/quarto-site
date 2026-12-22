/* Science in Perspective – continuous editorial reading.
   Native Quarto listing = the only authority for which essays may be loaded.
   Normal listing excludes drafts; editorial preview may expose them locally. */
(() => {
  'use strict';
  const root = document.getElementById('sip-essays-root');
  if (!root) return;
  const original = new URL(location.href);
  const offset = document.querySelector('meta[name="quarto:offset"]')?.content || './';
  const site = new URL(offset, original);
  const listingURL = new URL('essays.html', site);
  const filter = root.querySelector('#keyword-filter');
  const list = root.querySelector('.sip-essays');
  const initialReading = root.querySelector('.essay-reading');
  const normalize = url => new URL(url).pathname.replace(/\/index\.html$/, '/');
  const samePage = (a,b) => normalize(a) === normalize(b);
  const articleURL = value => {
    try {
      const u = new URL(value);
      return u.origin === site.origin && u.pathname.startsWith(site.pathname+'posts/') &&
        /(?:\.html|\/)$/.test(u.pathname) ? u : null;
    } catch (_) { return null; }
  };
  const parseEntries = (doc, base) => Array.from(doc.querySelectorAll('#sip-essays-root .essay-entry'))
    .map(e => {
      const href = e.querySelector('.essay-entry-link')?.getAttribute('href');
      if (!href) return null;
      const url = articleURL(new URL(href,base).href);
      if (!url) return null;
      let keywords = [];
      try { keywords = JSON.parse(decodeURIComponent(e.dataset.keywords || '%5B%5D')); } catch (_) {}
      return {url,title:e.querySelector('.essay-title')?.textContent.trim() || 'Essay',keywords};
    }).filter(Boolean).filter((entry,i,arr)=>arr.findIndex(x=>samePage(x.url,entry.url))===i);
  if (filter) {
    const tag = new URLSearchParams(original.search).get('keyword');
    if (tag) {
      filter.hidden=false;
      const label=root.querySelector('#keyword-filter-name');
      label.textContent=tag;
      const lang=new URLSearchParams(original.search).get('lang')==='es'?'es':'en';
      fetch(new URL('assets/editorial-taxonomy.json',site)).then(r=>r.ok?r.json():null).then(t=>{
        if(t?.keywords?.[tag]?.[lang])label.textContent=t.keywords[tag][lang];
      }).catch(()=>{});
      let shown=0;
      for (const entry of root.querySelectorAll('.essay-entry')) {
        let keys=[];try {keys=JSON.parse(decodeURIComponent(entry.dataset.keywords||'%5B%5D'));} catch (_) {}
        const match=keys.some(k=>k.toLocaleLowerCase()===tag.toLocaleLowerCase());
        entry.hidden=!match;if(match)shown++;
      }
      root.querySelector('#keyword-empty').hidden=shown>0;
      const empty=root.querySelector('.sip-no-essays:not(#keyword-empty)');if(empty)empty.hidden=true;
      return; // Explicit keyword searches retain the original archive and links.
    }
  }
  if (!initialReading && !list) return;
  // Freeze the original document base: native navbar, footer, search and other
  // relative URLs must continue to resolve after the visible URL changes.
  if (!document.querySelector('base')) {
    const base=document.createElement('base');base.href=original.href.split('#')[0];document.head.prepend(base);
  }
  // Quarto uses this offset for search and adaptive internal links.
  const offsetMeta=document.querySelector('meta[name="quarto:offset"]');
  if(offsetMeta)offsetMeta.content=site.pathname;

  const records=[];
  let entries=[],active=null,nextIndex=0,busy=false,observer=null,raf=0,compact=null,lock=false;
  const stateMarker='sipReader';
  const streamProgress=document.createElement('div');
  streamProgress.className='reading-progress';
  streamProgress.setAttribute('role','progressbar');
  streamProgress.setAttribute('aria-valuemin','0');streamProgress.setAttribute('aria-valuemax','100');
  streamProgress.setAttribute('aria-valuenow','0');streamProgress.append(document.createElement('span'));
  const sentinel=document.createElement('div');sentinel.className='sip-reader-next';
  sentinel.hidden=true;sentinel.setAttribute('role','status');
  const setReaderMode=()=>{
    root.classList.add('sip-continuous');document.body.classList.add('sip-continuous-reader');
    if(!streamProgress.isConnected)root.prepend(streamProgress);
    for(const link of document.querySelectorAll('#quarto-header .navbar-nav .nav-link')) {
      if(new URL(link.href,original).pathname===listingURL.pathname){
        link.classList.add('active');link.setAttribute('aria-current','page');
      }
    }
  };
  function safeAsset(value,base) {
    try {const u=new URL(value,base);return ['http:','https:','data:'].includes(u.protocol)?u.href:null;}catch(_){return null}
  }
  // An article may provide its own static editorial cover (figure.essay-cover)
  // or data-sip-cover-light/data-sip-cover-dark URL attributes. Only the
  // default artwork uses the pre-approved conceptual visuals.
  function cover(node,url) {
    if(node.querySelector(':scope > .essay-cover'))return;
    const fig=document.createElement('figure');fig.className='essay-cover';
    const group=url.pathname.includes('/la-existencia-objetiva/')?'existence':'research';
    for(const mode of ['light','dark']){
      const custom=node.getAttribute('data-sip-cover-'+mode)||node.getAttribute('data-sip-cover-light');
      const img=document.createElement('img');img.className='cover-'+mode;
      img.src=safeAsset(custom||new URL('assets/images/exhibit-'+group+'-'+mode+'.webp',site),url);
      img.alt=node.getAttribute('data-sip-cover-alt')||
        (group==='existence'?'Ilustración conceptual de lentes y una esfera, distintas perspectivas de un mismo objeto.':'Ilustración conceptual de agrupaciones y relaciones.');
      img.width=1152;img.height=504;img.decoding='async';img.loading='lazy';fig.append(img);
    }
    node.prepend(fig);
  }
  function avatar(node) {
    const byline=node.querySelector('.reading-byline');
    if(!byline||byline.querySelector('.author-avatar'))return;
    const author=[...byline.querySelectorAll('a')].some(a=>a.href.includes('orcid.org/0000-0003-2375-131X'));
    if(!author)return; // Never assign Flavio's portrait to other contributors.
    const img=document.createElement('img');img.className='author-avatar';
    img.src=new URL('assets/images/authors/profile_FFContreras.jpg',site).href;
    img.alt='';img.width=48;img.height=48;img.decoding='async';byline.prepend(img);
  }
  function normalizeResources(node,url) {
    for(const el of node.querySelectorAll('[data-sip-montage]')){
      const u=safeAsset(el.getAttribute('data-sip-montage'),url);
      if(u)el.style.setProperty('--montage','url("'+u.replace(/"/g,'%22')+'")');
    }
    for(const e of node.querySelectorAll('[src], [href], [poster], [srcset]')){
      for(const attr of ['src','href','poster']){
        const value=e.getAttribute(attr);if(!value)continue;
        const safe=safeAsset(value,url);
        if(safe)e.setAttribute(attr,safe);
        else if(!/^(mailto:|tel:)/i.test(value))e.removeAttribute(attr);
      }
      // Relative image candidates must resolve against the source article.
      if(e.hasAttribute('srcset')&&!e.getAttribute('srcset').includes('data:')){
        e.setAttribute('srcset',e.getAttribute('srcset').split(',').map(candidate=>{
          const [v,...rest]=candidate.trim().split(/\s+/);return [safeAsset(v,url)||v,...rest].join(' ');
        }).join(', '));
      }
    }
  }
  function prepare(node,url,title,draft,number) {
    // Imported article IDs are namespaced; canonical fragments retain the
    // original IDs, so copied references work on an independently loaded page.
    const ids=new Map();
    const prefix='sip-e'+number+'-';
    for(const el of node.querySelectorAll('[id]')){
      const old=el.id;
      ids.set(old,el);
      el.dataset.sipOriginalId=old;
      // Keep the directly loaded document's IDs for native Quarto compatibility.
      if(node!==initialReading)el.id=prefix+old;
    }
    for(const el of node.querySelectorAll('[aria-labelledby],[aria-describedby],[aria-controls],[for]')){
      for(const attr of ['aria-labelledby','aria-describedby','aria-controls','for']){
        const value=el.getAttribute(attr);if(value)el.setAttribute(attr,value.split(/\s+/).map(v=>ids.get(v)?.id||v).join(' '));
      }
    }
    const anchored=[];
    for(const link of node.querySelectorAll('a[href]')){
      const href=link.getAttribute('href');
      if(href.startsWith('#')){
        const key=decodeURIComponent(href.slice(1));
        if(ids.has(key)){
          link.dataset.sipFragment=key;
          const dest=new URL(url);dest.hash=key;link.href=dest.href;
          anchored.push(link);
        }
      }
    }
    normalizeResources(node,url);
    for(const script of node.querySelectorAll('script'))script.remove();
    for(const oldProgress of node.querySelectorAll('.reading-progress'))oldProgress.remove();
    const body=node.querySelector('.reading-body');
    const toc=node.querySelector('.reading-toc');
    const head=node.querySelector('.reading-head');
    if(!body||!head)return null;
    avatar(node);cover(node,url);
    if(draft){
      const note=document.createElement('p');note.className='sip-stream-draft';
      note.textContent=(node.getAttribute('lang')||document.documentElement.lang)==='en'?'Editorial draft':'Borrador editorial';
      (head.querySelector('.reading-heading')||head).prepend(note);
    }
    const readingTitle=head.querySelector('h1')?.textContent.replace(/\s+/g,' ').trim()||title;
    const record={node,url,title:readingTitle,ids,toc,links:[...node.querySelectorAll('.reading-toc a[data-sip-fragment]')],body,draft};
    const words=[...body.querySelectorAll('.essay-section:not(.reading-references)>p,.essay-section:not(.reading-references) h2,.reading-pull p')]
      .map(e=>e.textContent).join(' ').trim().split(/\s+/).filter(Boolean).length;
    const time=node.querySelector('[data-sip-original-id="read-time"]');
    if(time)time.textContent=Math.max(1,Math.ceil(words/220))+((node.getAttribute('lang')||'en').startsWith('es')?' min de lectura':' min read');
    if(toc)toc.open=root.clientWidth>900;
    node.querySelector('[data-sip-original-id="print-essay"]')?.addEventListener('click',()=>{
      root.dataset.printEssay='true';node.classList.add('print-active');
      window.print();delete root.dataset.printEssay;node.classList.remove('print-active');
    });
    node.querySelector('[data-sip-original-id="share-essay"]')?.addEventListener('click',async()=>{
      const feedback=node.querySelector('[data-sip-original-id="share-feedback"]');
      const u=new URL(record.url);u.search='';u.hash='';
      try{await navigator.clipboard.writeText(u.href);if(feedback)feedback.textContent='Enlace copiado';}
      catch(_){if(feedback)feedback.textContent='No se pudo copiar; utiliza la barra de direcciones.';}
    });
    node.addEventListener('click',event=>{
      const link=event.target.closest('a[data-sip-fragment]');
      if(!link||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
      const fragment=link.dataset.sipFragment,target=ids.get(fragment);
      if(!target)return;
      event.preventDefault();event.stopPropagation();navigate(record,fragment,true);
    },true);
    return record;
  }
  async function getDocument(url) {
    const response=await fetch(url.href,{credentials:'same-origin'});
    if(!response.ok)throw new Error('HTTP '+response.status);
    const resolved=new URL(response.url||url);
    if(resolved.origin!==site.origin)throw new Error('Unexpected origin');
    return {doc:new DOMParser().parseFromString(await response.text(),'text/html'),url:resolved};
  }
  async function load(entry) {
    const {doc,url}=await getDocument(entry.url);
    const node=doc.querySelector('#sip-essays-root .essay-reading');
    if(!node)throw new Error('No rendered editorial article');
    const imported=document.importNode(node,true);
    imported.setAttribute('lang',doc.documentElement.lang||'en');
    return prepare(imported,url,entry.title,!!doc.querySelector('#quarto-draft-alert'),records.length+1);
  }
  function add(record) {
    if(!record)throw new Error('Missing essay body');
    records.push(record);
    if(!record.node.isConnected)root.insertBefore(record.node,sentinel);
    // Imported Quarto math is static markup until MathJax typesets it.
    if(window.MathJax?.typesetPromise)window.MathJax.typesetPromise([record.node]).catch(()=>{});
  }
  function setURL(record,fragment='',push=false) {
    const u=new URL(record.url);u.search='';u.hash=fragment;
    if(u.href!==location.href)history[push?'pushState':'replaceState']({[stateMarker]:u.href},'',u.href);
    document.title=record.title+' — Science in Perspective';
  }
  function navigate(record,fragment='',push=false) {
    const el=fragment?record.ids.get(fragment):record.node;
    if(!el)return;
    lock=true;active=record;setURL(record,fragment,push);
    el.scrollIntoView({block:'start',behavior:'instant'});
    requestAnimationFrame(()=>{lock=false;schedule();});
  }
  function update() {
    raf=0;if(lock||!records.length)return;
    const line=Math.max(110,innerHeight*.33);
    let current=records[0];
    for(const r of records)if(r.node.getBoundingClientRect().top<=line)current=r;
    if(active!==current){active=current;setURL(current);}
    const r=current.node.getBoundingClientRect();
    const value=Math.round(Math.max(0,Math.min(1,(line-r.top)/Math.max(1,r.height-innerHeight*.65)))*100);
    streamProgress.style.setProperty('--progress',value+'%');
    streamProgress.setAttribute('aria-valuenow',String(value));
    streamProgress.setAttribute('aria-label','Progreso: '+current.title);
    let selected=current.links[0];
    for(const a of current.links){if(current.ids.get(a.dataset.sipFragment)?.getBoundingClientRect().top<=line)selected=a;}
    for(const a of current.links){if(a===selected)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');}
  }
  function schedule(){if(!raf)raf=requestAnimationFrame(update);}
  async function appendNext() {
    if(busy||nextIndex>=entries.length)return;
    busy=true;const entry=entries[nextIndex];
    sentinel.hidden=false;sentinel.textContent='Cargando ensayo…';
    try{
      const record=await load(entry);
      add(record);nextIndex++;sentinel.textContent='';sentinel.hidden=nextIndex>=entries.length;
      observer?.unobserve(sentinel);if(nextIndex<entries.length)requestAnimationFrame(()=>observer?.observe(sentinel));
      schedule();
    }catch(_){
      // A missing or malformed article never traps the reader: canonical link.
      sentinel.replaceChildren();
      const link=document.createElement('a');link.href=entry.url.href;link.textContent='Abrir siguiente ensayo';
      sentinel.append(link);sentinel.hidden=false;observer?.disconnect();
    }finally{busy=false;}
  }
  function watch() {
    if(nextIndex>=entries.length)return;
    sentinel.hidden=false;
    observer=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting))appendNext();},{rootMargin:'1100px 0px'});
    observer.observe(sentinel);
  }
  async function init() {
    root.append(sentinel);
    try {
      if(initialReading){
        initialReading.setAttribute('lang',document.documentElement.lang||'en');
        const record=prepare(initialReading,original,document.title,!!document.querySelector('#quarto-draft-alert'),1);
        if(!record)return;
        add(record);setReaderMode();
        active=record;
        if(original.hash&&record.ids.has(decodeURIComponent(original.hash.slice(1))))navigate(record,decodeURIComponent(original.hash.slice(1)));
        try{
          const {doc,url}=await getDocument(listingURL);
          const all=parseEntries(doc,url);const i=all.findIndex(e=>samePage(e.url,original));
          entries=i>=0?all.slice(i+1):[];
        }catch(_){entries=[];}
      }else{
        entries=parseEntries(document,original);
        if(!entries.length)return;
        const record=await load(entries[0]);add(record);nextIndex=1;
        list.hidden=true;setReaderMode();
      }
      window.addEventListener('scroll',schedule,{passive:true});
      window.addEventListener('resize',schedule);
      new ResizeObserver(()=>{
        const next=root.clientWidth<=900;
        if(compact!==next){records.forEach(r=>{if(r.toc)r.toc.open=!next;});compact=next;}
        schedule();
      }).observe(root);
      window.addEventListener('popstate',()=>{
        const u=new URL(location.href);
        const r=records.find(r=>samePage(r.url,u));
        if(r)navigate(r,decodeURIComponent(u.hash.slice(1)));
        else location.reload(); // Native permanent link/archive remains authoritative.
      });
      schedule();watch();
    }catch(_){
      // List/individual Quarto pages remain readable without enhancement.
      if(list)list.hidden=false;
      sentinel.hidden=true;
    }
  }
  init();
})();
