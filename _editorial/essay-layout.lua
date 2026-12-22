-- Shared, metadata-driven essay components; the scientific body stays in the QMD.
local function text(v) return v and pandoc.utils.stringify(v) or "" end
local function escape(v)
  return (text(v):gsub("&","&amp;"):gsub("<","&lt;"):gsub(">","&gt;"):gsub('"',"&quot;"):gsub("'","&#39;"))
end
local function signed(s)
  local pre,last = s:match("^(.*%s)(%S+)$")
  return escape(pre or "") .. '<span class="sip-signature">' .. escape(last or s) .. '</span>'
end
local function has_class(el, cls)
  for _, v in ipairs(el.classes or {}) do if v == cls then return true end end
  return false
end
function Pandoc(doc)
  if not doc.meta["publication-id"] then return doc end
  local has_head = false
  doc:walk({Div=function(el) if has_class(el,"sip-metadata-head") then has_head=true end end})
  if not has_head then return doc end
  local f=assert(io.open(quarto.project.directory.."/assets/editorial-taxonomy.json","r"))
  local taxonomy=pandoc.json.decode(f:read("*a")); f:close()
  local meta=doc.meta
  local lang=text(meta.lang)=="es" and "es" or "en"
  local es=lang=="es"
  local title=text(meta.title)
  local primary,secondary=title:match("^([^:]+:)%s+(.+)$")
  local heading=primary and ('<span class="title-primary">'..escape(primary)..'</span> <span class="title-secondary">'..signed(secondary)..'</span>') or signed(title)
  local tags={}
  for _,key in ipairs(meta.keywords or {}) do
    local id=text(key)
    local label=taxonomy.keywords[id][lang]
    table.insert(tags,'<a class="essay-keyword" href="../../../essays.html?keyword='..escape(id)..'&amp;lang='..lang..'">'..escape(label)..'</a>')
  end
  local authors={}
  for _,a in ipairs(meta.authors or {}) do
    local name=text(a.name and a.name.literal)
    local orcid=text(a.orcid)
    local link=orcid~="" and ('<a class="author-orcid" href="https://orcid.org/'..escape(orcid)..'" target="_blank" rel="noopener" aria-label="ORCID: '..escape(name)..'"><span aria-hidden="true">iD</span></a>') or ""
    table.insert(authors,"<span>"..escape(name).."</span>"..link)
  end
  local cover=""
  if text(meta.image)~="" then
    local dark=text(meta["image-dark"])
    if dark=="" then dark=text(meta.image) end
    cover='<figure class="essay-cover"><img class="cover-light" src="'..escape(meta.image)..'" alt="'..escape(meta["image-alt"])..'" width="1152" height="504" loading="lazy" decoding="async"><img class="cover-dark" src="'..escape(dark)..'" alt="'..escape(meta["image-alt"])..'" width="1152" height="504" loading="lazy" decoding="async"></figure>'
  end
  local head=cover..[[
<div class="reading-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
<header class="reading-head">
<div class="reading-heading">
<h1>]]..heading..[[</h1>
<nav class="essay-keywords" aria-label="]]..(es and "Palabras clave seleccionadas" or "Selected keywords")..'">'..table.concat(tags)..[[</nav>
<div class="reading-byline">]]..table.concat(authors," ")..[[</div>
</div>
<div class="reading-tools">
<span id="read-time" aria-label="]]..(es and "Tiempo estimado de lectura" or "Estimated reading time")..[["></span>
<div class="reading-actions">
<button type="button" id="share-essay" aria-label="]]..(es and "Copiar enlace" or "Copy link")..[[" title="]]..(es and "Copiar enlace" or "Copy link")..[["><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13.5a4.5 4.5 0 0 0 6.4 0l3.2-3.2a4.5 4.5 0 0 0-6.4-6.4l-1.8 1.8m2.6 4.8a4.5 4.5 0 0 0-6.4 0l-3.2 3.2a4.5 4.5 0 0 0 6.4 6.4l1.8-1.8"></path></svg></button>
<button type="button" id="print-essay" aria-label="]]..(es and "Imprimir o guardar como PDF" or "Print or save as PDF")..[[" title="]]..(es and "Imprimir o guardar como PDF" or "Print or save as PDF")..[["><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 9V3h10v6M7 17H4V9h16v8h-3M7 14h10v7H7zm9-2h1"></path></svg></button>
</div>
<span class="reading-feedback" id="share-feedback" role="status"></span>
</div>
</header>]]
  local toc={}
  doc:walk({Header=function(h)
    if h.level==2 and h.identifier~="" then
      table.insert(toc,'<a href="#'..escape(h.identifier)..'">'..escape(h.content)..'</a>')
    end
  end})
  local nav='<details class="reading-toc" id="reading-toc" open><summary>'..(es and "En este artículo" or "In this article")..'</summary><nav aria-label="'..(es and "Contenido del ensayo" or "Essay contents")..'">'..table.concat(toc)..'</nav></details>'
  return doc:walk({Div=function(el)
    if has_class(el,"sip-metadata-head") then return pandoc.RawBlock("html",head) end
    if has_class(el,"sip-metadata-toc") then return pandoc.RawBlock("html",nav) end
  end})
end
