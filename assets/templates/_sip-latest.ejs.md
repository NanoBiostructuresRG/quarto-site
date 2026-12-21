```{=html}
<% const entries=items.slice(0,3); const getCategory = item => Array.isArray(item.categories) ? item.categories : (item.categories? [item.categories]:[]); const category = item => {const c=getCategory(item); const primary=['Perspectives','Software','Research','Tutorials'].find(x=>String(item.path||'').includes('/posts/'+x.toLowerCase()+'/'));return primary || c.find(x=>['Perspectives','Software','Research','Tutorials'].includes(x)) || 'Research'}; const cover = item => {const c=category(item);return (typeof item.image==='string' && item.image && !item.image.includes('placeholder'))?item.image:(c==='Perspectives'?'assets/images/editorial-existence.webp':c==='Software'?'assets/images/editorial-software.webp':'assets/images/editorial-research.webp')}; const text = x => String(x||'').replace(/<[^>]*>/g,'').trim(); const last = x=>{let t=text(x), i=t.lastIndexOf(' ');return [i<0?'':t.slice(0,i+1),i<0?t:t.slice(i+1)]}; %>
<div class="sip-entries">
<% if (!entries.length) { %><p class="sip-empty">New articles will appear here.</p><% } %>
<% for (let i=0;i<entries.length;i++){ const item=entries[i], t=last(item.title), c=category(item); if(i===1){ %><div class="sip-recent"><% } %>
<article<% if(i===0){ %> class="sip-feature"<% } %>>
 <a href="<%= item.path %>" aria-label="<%= text(item.title) %>"><img class="sip-cover" src="<%= cover(item) %>" alt="" width="720" height="480" loading="lazy"></a>
 <div class="sip-publication-copy"><a class="sip-publication-category" href="<%= c.toLowerCase() %>.html"><%= c %></a>
 <h3 class="listing-title"><a href="<%= item.path %>"><%= t[0] %><span class="sip-signature"><%= t[1] %></span></a></h3>
 <% if(text(item.description)){ %><p><%= text(item.description) %></p><% } %></div>
</article>
<% } if(entries.length>1){ %></div><% } %>
</div>
```
