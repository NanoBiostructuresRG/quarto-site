-- The approved website reading shell has no PDF counterpart.
local shell = { ["essay-reading"]=true, ["reading-layout"]=true, ["reading-body"]=true,
  ["sip-metadata-head"]=true, ["sip-metadata-toc"]=true }
function Div(el)
  if el.identifier == "sip-essays-root" then return el.content end
  for _, class in ipairs(el.classes) do
    if shell[class] then return el.content end
  end
end
function RawBlock(el)
  if el.format == "html" and el.text:match("^%s*<!%-%-.*%-%->%s*$") then return {} end
  if el.format == "html" and el.text:match('^%s*<script defer src="%.%./%.%./%.%./assets/scripts/sip%-essays%.js"></script>%s*$') then return {} end
  error("PDF: unsupported raw block (" .. el.format .. "); convert it to native Quarto before rendering.")
end
function RawInline(el)
  error("PDF: unsupported raw inline (" .. el.format .. "); convert it to native Quarto before rendering.")
end
function Image(el)
  if el.src:match("^%a[%w+.-]*:") or el.src:match("^[/\\]") or el.src:match("%.%.[/\\]") then
    error("PDF: all images must be local to the article directory: " .. el.src)
  end
end
