-- Pandoc filter for bin/epub: keep cross-chapter anchors in the source while
-- the target chapter is only an excerpt. With --file-scope, a link to a
-- heading becomes "#chN.md__anchor"; if no element carries that id, point it
-- at the chapter heading ("#chN.md__top") instead of leaving a dead link.

local ids = {}

local function collect(el)
  if el.identifier and el.identifier ~= "" then
    ids[el.identifier] = true
  end
end

local function fix(link)
  local target = link.target:match("^#(.+)$")
  if not target or ids[target] then
    return nil
  end
  local file = target:match("^(.-%.md)__")
  if file and ids[file .. "__top"] then
    io.stderr:write("epub: missing anchor " .. target .. ", linking to chapter top\n")
    link.target = "#" .. file .. "__top"
    return link
  end
end

function Pandoc(doc)
  doc:walk({ Block = collect, Inline = collect })
  return doc:walk({ Link = fix })
end
