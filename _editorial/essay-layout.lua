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
  local editorial=text(meta["article-type"])=="editorial"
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
  local badge=editorial and '<span class="sip-article-type">Editorial</span>' or ""
  local keywords=(not editorial) and ('<nav class="essay-keywords" aria-label="'..(es and "Palabras clave seleccionadas" or "Selected keywords")..'">'..table.concat(tags)..'</nav>') or ""
  local archive=""
  if editorial then
    local doi=text(meta.doi)
    local date=text(meta.date)
    local planned=text(meta["planned-publication-date"])
    local isplanned=date=="" and planned~=""
    if isplanned then date=planned end
    if doi~="" then archive=archive..'<a href="https://doi.org/'..escape(doi)..'">DOI: '..escape(doi)..'</a> ' end
    if date~="" then
      local date_label=isplanned and (es and "Publicación prevista: " or "Planned publication: ") or (es and "Publicado: " or "Published: ")
      archive=archive..'<span>'..date_label..'<time datetime="'..escape(date)..'">'..escape(date)..'</time></span> '
    end
    if text(meta["translated-title"])~="" then
      archive=archive..'<a href="#english-version" lang="en">Read in English</a> '
    end
    archive='<div class="sip-editorial-archive">'..archive..'<a rel="license" href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></div>'
  end
  local head=cover..[[
<div class="reading-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
<header class="reading-head">
<div class="reading-heading">
]]..badge..[[
<h1>]]..heading..[[</h1>
]]..keywords..[[
<div class="reading-byline">]]..table.concat(authors," ")..[[</div>
]]..archive..[[
</div>
<div class="reading-tools">
<span id="read-time" aria-label="]]..(es and "Tiempo estimado de lectura" or "Estimated reading time")..[["></span>
<div class="reading-actions">
<button type="button" id="share-essay" aria-label="]]..(es and "Copiar enlace" or "Copy link")..[[" title="]]..(es and "Copiar enlace" or "Copy link")..[["><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13.5a4.5 4.5 0 0 0 6.4 0l3.2-3.2a4.5 4.5 0 0 0-6.4-6.4l-1.8 1.8m2.6 4.8a4.5 4.5 0 0 0-6.4 0l-3.2 3.2a4.5 4.5 0 0 0 6.4 6.4l1.8-1.8"></path></svg></button>
<a id="article-pdf" data-sip-pdf="true" hidden target="_blank" rel="noopener" aria-label="]]..(es and "Abrir PDF editorial" or "Open editorial PDF")..[[" title="]]..(es and "Abrir PDF editorial" or "Open editorial PDF")..[["><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h7l5 5v13H7zM14 3v6h5M10 14h6M10 17h6"></path></svg></a>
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
  if editorial and #toc==0 then nav="" end
  return doc:walk({Div=function(el)
    if has_class(el,"sip-metadata-head") then return pandoc.RawBlock("html",head) end
    if has_class(el,"sip-metadata-toc") then return pandoc.RawBlock("html",nav) end
  end})
end
