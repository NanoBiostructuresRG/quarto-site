```{=html}
<%
const plain = value => String(value || '').replace(/<[^>]+>/g,' ').replace(/&amp;/g,'&').replace(/\s+/g,' ').trim();
const entries = items;
for (const entry of entries) {
 const title=plain(entry.title), words=title.split(' '), last=words.pop();
 const tags=(Array.isArray(entry.keywords)?entry.keywords:[entry.keywords]).map(plain).filter(Boolean);
%>
<article class="essay-entry" data-keywords="<%= encodeURIComponent(JSON.stringify(tags)) %>">
 <a href="<%= entry.path %>" class="essay-entry-link">
  <div class="essay-copy">
   <h2 class="essay-title listing-title"><%= words.join(' ') %><% if(words.length){ %> <% } %><span class="sip-signature"><%= last %></span></h2>
   <% if(plain(entry.description)){ %><p class="essay-description"><%= plain(entry.description) %></p><% } %>
  </div>
  <span class="essay-arrow" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14m-6-6 6 6-6 6"></path></svg></span>
 </a>
</article>
<% } if(!entries.length){ %><p class="sip-no-essays">New essays will appear here.</p><% } %>
```
