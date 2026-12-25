```{=html}
<%
const text = x => String(x || '').replace(/<[^>]*>/g, ' ').replace(/&#(x[0-9a-f]+|[0-9]+);|&(amp|lt|gt|quot|apos|nbsp);/gi, (m,n,e) => { if(n){const v=n[0].toLowerCase()==='x'?parseInt(n.slice(1),16):parseInt(n,10);return Number.isFinite(v)&&v>0&&v<=0x10ffff?String.fromCodePoint(v):m}return ({amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:' '})[e.toLowerCase()]||m }).replace(/\s+/g,' ').trim();
const excerpt = x => { const t=text(x); if(t.length<=180)return t; const cut=t.slice(0,180),i=cut.lastIndexOf(' '); return cut.slice(0,i>0?i:180).replace(/[\s,;:.]+$/,'')+'…'; };
const valid = ['Essays','Features','Guides'];
const category = item => {
 const cats=Array.isArray(item.categories)?item.categories:[item.categories];
 return cats.find(c=>valid.includes(c)) || 'Publication';
};
const scene = c => c==='Essays'?'existence':c==='Guides'?'software':'research';
const titleParts = title => {
 const words = text(title).split(' ').filter(Boolean);
 if(words.length<2)return ['',[],words[0]||''];
 let best=1,dist=Infinity;
 for(let i=1;i<words.length;i++){const l=words.slice(0,i).join(' '),r=words.slice(i).join(' '),score=Math.abs(l.length-r.length);if(score<dist){best=i;dist=score}}
 return [words.slice(0,best).join(' '),words.slice(best,-1),words[words.length-1]];
};
const inaugural = i => i["article-type"]==="editorial" && (i.draft===true || String(i.draft).toLowerCase()==="true" || /(?:^|\/)posts\/drafts\//.test(String(i.path || "").replace(/\\/g,"/")));
const ordered = [...items].sort((a,b)=>Number(inaugural(b))-Number(inaugural(a)));
const entries=ordered.slice(0,3);
%>
<div class="exhibit-list">
<% if (!entries.length) { %><p class="sip-empty">New articles will appear here.</p><% } %>
<% for (const item of entries){const c=category(item),kind=scene(c),t=titleParts(item.title); %>
<article class="exhibit-panel" data-scene="<%= kind %>">
 <div class="exhibit-media" aria-hidden="true">
  <img class="exhibit-art" data-mode="light" src="assets/images/exhibit-<%= kind %>-light.webp" width="1152" height="504" alt="" loading="lazy" decoding="async">
  <img class="exhibit-art" data-mode="dark" src="assets/images/exhibit-<%= kind %>-dark.webp" width="1152" height="504" alt="" loading="lazy" decoding="async">
 </div>
 <div class="exhibit-copy">
 <% if(valid.includes(c)){ %><a class="sip-publication-category" href="<%= c.toLowerCase() %>.html"><%= item["article-type"]==="editorial"?"Editorial":c %></a><% }else{ %><span class="sip-publication-category"><%= c %></span><% } %>
 <h3 class="listing-title"><a href="<%= item.path %>"><% if(t[0]){ %><span class="sip-title-line"><%= t[0] %></span> <% } %><% if(t[1].length){ %><%= t[1].join(' ') %> <% } %><span class="sip-signature"><%= t[2] %></span></a></h3>
 <% if(excerpt(item.description)){ %><p><%= excerpt(item.description) %></p><% } %>
 </div>
</article>
<% } %>
</div>
```
