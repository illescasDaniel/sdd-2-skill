#!/usr/bin/env python3
"""Markdown feature page to HTML fragment: the Markdown subset, the chat view and embedded assets (standard library only).

Used by md_view.py; it is not a command of its own. The chat view's look lives in md_render.css next to this file.
"""
import base64
import html as htmllib
import re
from pathlib import Path

TAB_NAMES = {"design": "Design", "spec": "Spec", "arch": "Architecture", "build": "Build",
             "verify": "Verify", "appr": "Approvals"}

STATUS_CLASS = {"approved": "ok", "done": "ok", "pass": "ok", "awaiting approval": "wait",
                "in progress": "wait", "not started": "todo", "blocked": "bad", "needs work": "bad",
                "n/a": "todo", "skipped": "todo", "unavailable": "todo"}

MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
        ".webp": "image/webp", ".svg": "image/svg+xml"}

FENCE = re.compile(r"^\s*(?P<fence>```|~~~)(?P<info>.*)$")

MERMAID_TYPES = ("sequenceDiagram", "flowchart", "graph", "classDiagram", "stateDiagram", "stateDiagram-v2",
                 "erDiagram", "journey", "gantt", "pie", "mindmap", "timeline", "gitGraph", "C4Context",
                 "C4Container", "C4Component", "C4Dynamic", "C4Deployment", "quadrantChart", "requirementDiagram",
                 "sankey-beta", "xychart-beta", "block-beta", "architecture-beta", "packet-beta", "kanban")

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
MIN_HEADING = "###"  # headings inside a tab start at h3; h1 and h2 belong to the page
MAX_HEADING = "######"

LIST_ITEM = re.compile(r"^(?P<indent>\s*)(?P<marker>[-*+]|\d+[.)])\s+(?P<text>.*)$")

TABLE_SEP = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")

RULE = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")

RAW_START = re.compile(r"^\s{0,3}<(/?[a-zA-Z][\w-]*|!--)")

INLINE_TAG = re.compile(r"</?(?:span|br|kbd|sub|sup|mark|small|b|i|u|em|strong)(?:\s[^<>]*)?/?>")

CODE_SPAN = re.compile(r"(`[^`\n]+`)")

IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")

LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")

BOLD = re.compile(r"\*\*(.+?)\*\*")

ITALIC = re.compile(r"(?<![\w*])\*(?!\s)([^*]+?)\*(?![\w*])")

SRC_ATTR = re.compile(r'(?P<head>\ssrc=")(?P<value>[^"]*)(?P<tail>")')

def _first_match(pattern, line):
    """A regex match that the caller has already established exists (keeps the type checker quiet)."""
    m = pattern.match(line)
    if m is None:
        raise ValueError("line does not match %s: %r" % (pattern.pattern, line))
    return m

def inline_text(s: str) -> str:
    out, pos = [], 0
    for m in INLINE_TAG.finditer(s):
        out.append(_rich(s[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(_rich(s[pos:]))
    return "".join(out)

def _rich(s: str) -> str:
    s = htmllib.escape(s)
    s = IMG.sub(lambda m: '<img alt="%s" src="%s">' % (m.group(1), m.group(2)), s)
    s = LINK.sub(lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), s)
    s = BOLD.sub(r"<strong>\1</strong>", s)
    return ITALIC.sub(r"<em>\1</em>", s)

def inline(text: str) -> str:
    out = []
    for k, piece in enumerate(CODE_SPAN.split(text)):
        if k % 2:
            out.append("<code>%s</code>" % htmllib.escape(piece[1:-1]))
        else:
            out.append(inline_text(piece))
    return "".join(out)

def split_row(s: str):
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]

def table_html(head, rows) -> str:
    width = len(head)
    body = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in (r + [""] * (width - len(r)))[:width])
                   for r in rows)
    ths = "".join("<th>%s</th>" % inline(c) for c in head)
    return '<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (ths, body)

def starts_block(lines, i) -> bool:
    line = lines[i]
    s = line.strip()
    if not s:
        return True
    if FENCE.match(line) or HEADING.match(s) or s.startswith(">") or LIST_ITEM.match(line):
        return True
    if RULE.match(s) or RAW_START.match(line):
        return True
    return s.startswith("|") and i + 1 < len(lines) and "|" in lines[i + 1] and bool(TABLE_SEP.match(lines[i + 1].strip()))

def parse_list(lines, i, indent):
    """List items at this indentation starting at lines[i]; returns (html, next index)."""
    ordered = _first_match(LIST_ITEM, lines[i]).group(2)[0].isdigit()
    items = []
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            nxt = LIST_ITEM.match(lines[j]) if j < len(lines) else None
            if nxt and len(nxt.group(1)) == indent:
                i = j
                continue
            break
        m = LIST_ITEM.match(line)
        if not m:
            break
        depth = len(m.group(1))
        if depth < indent:
            break
        if depth > indent:  # an item indented under no parent: nest it as its own list item
            sub, i = parse_list(lines, i, depth)
            items.append("<li>%s</li>" % sub)
            continue
        body = [m.group("text")]
        i += 1
        while i < len(lines) and lines[i].strip() and not LIST_ITEM.match(lines[i]) \
                and len(lines[i]) - len(lines[i].lstrip()) > indent:
            body.append(lines[i].strip())
            i += 1
        sub = ""
        if i < len(lines):
            nested = LIST_ITEM.match(lines[i])
            if nested and len(nested.group(1)) > indent:
                sub, i = parse_list(lines, i, len(nested.group(1)))
        items.append("<li>%s%s</li>" % (inline(" ".join(body)), sub))
    tag = "ol" if ordered else "ul"
    return "<%s>%s</%s>" % (tag, "".join(items), tag), i

def mermaid_blocks(lines):
    """Every ```mermaid fence in order: (line number of the opening fence, 1-based; source text)."""
    blocks, fence, start, body = [], None, 0, []
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if fence is None and m:
            fence, start, body = m.group("fence"), i + 1, []
            is_mermaid = m.group("info").strip().lower() == "mermaid"
            if not is_mermaid:
                body = None
        elif fence is not None and line.strip().startswith(fence):
            if body is not None:
                blocks.append((start, "\n".join(body)))
            fence = None
        elif fence is not None and body is not None:
            body.append(line)
    return blocks

def mermaid_type(source: str):
    """The diagram keyword that opens a Mermaid source, skipping blanks, %% comments and a --- config block; else None."""
    lines = iter(source.split("\n"))
    for line in lines:
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        if s == "---":  # YAML config block: skip to its closing line
            if not any(l.strip() == "---" for l in lines):
                return None
            continue
        word = re.split(r"[\s;]", s, maxsplit=1)[0]
        return word if word in MERMAID_TYPES else None
    return None

def md_to_html(lines) -> str:
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if FENCE.match(line):
            fence = _first_match(FENCE, line).group("fence")
            i += 1
            body = []
            while i < n and not lines[i].strip().startswith(fence):
                body.append(lines[i])
                i += 1
            i += 1
            code = "<pre><code>%s</code></pre>" % htmllib.escape("\n".join(body))
            if _first_match(FENCE, line).group("info").strip().lower() == "mermaid":
                code = ('<figure class="mermaid-src"><figcaption>Diagram (Mermaid source; drawn when the viewer allows '
                        'scripts)</figcaption>%s</figure>' % code)
            out.append(code)
            continue
        m = HEADING.match(s)
        if m:
            level = min(max(len(m.group(1)), len(MIN_HEADING)), len(MAX_HEADING))
            out.append("<h%d>%s</h%d>" % (level, inline(m.group(2)), level))
            i += 1
            continue
        if RULE.match(s):
            out.append("<hr>")
            i += 1
            continue
        if s.startswith(">"):
            body = []
            while i < n and lines[i].strip().startswith(">"):
                body.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>%s</blockquote>" % md_to_html(body))
            continue
        if s.startswith("|") and i + 1 < n and "|" in lines[i + 1] and TABLE_SEP.match(lines[i + 1].strip()):
            head = split_row(s)
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i].strip()))
                i += 1
            out.append(table_html(head, rows))
            continue
        if LIST_ITEM.match(line):
            html_list, i = parse_list(lines, i, len(_first_match(LIST_ITEM, line).group(1)))
            out.append(html_list)
            continue
        if RAW_START.match(line):
            block = []
            while i < n and lines[i].strip():
                block.append(lines[i])
                i += 1
            out.append("\n".join(block))
            continue
        para = [s]
        i += 1
        while i < n and not starts_block(lines, i):
            para.append(lines[i].strip())
            i += 1
        text = " ".join(para)
        cls = ' class="note gate"' if text.startswith("**Gate:**") else ""
        out.append("<p%s>%s</p>" % (cls, inline(text)))
    return "\n".join(out)

def strip_raw_html(lines):
    """Markdown view: a raw HTML block (diagram, visual) becomes one placeholder line."""
    out, i, n = [], 0, len(lines)
    fence = None
    while i < n:
        line = lines[i]
        if fence is None and FENCE.match(line):
            fence = _first_match(FENCE, line).group(1)
        elif fence is not None and line.strip().startswith(fence):
            fence = None
        elif fence is None and RAW_START.match(line):
            block = []
            while i < n and lines[i].strip():
                block.append(lines[i])
                i += 1
            if re.search(r"<(svg|img|div|figure|table|picture)\b", "\n".join(block), re.I):
                out.append("_[Visual: open the page in an HTML viewer to see it]_")
            else:  # details, summary and similar wrappers: keep their text, drop the tags
                out.extend(text for text in (re.sub(r"<[^>]+>", "", b).strip() for b in block) if text)
            continue
        out.append(line)
        i += 1
    return out

def embed_assets(fragment: str, base: Path) -> str:
    def repl(m):
        src = htmllib.unescape(m.group(2))
        if re.match(r"(data:|https?:|//|#)", src, re.I):
            return m.group(0)
        path = (base / src)
        if not path.is_file():
            raise ValueError("image %s not found next to the page" % src)
        mime = MIME.get(path.suffix.lower())
        if not mime:
            raise ValueError("image %s has an unsupported type (use PNG, JPG, GIF, WEBP or SVG)" % src)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return '%sdata:%s;base64,%s%s' % (m.group("head"), mime, data, m.group("tail"))
    return SRC_ATTR.sub(repl, fragment)

CSS_FILE = Path(__file__).with_name("md_render.css")  # the look of the chat view; edit it there

# Draws every Mermaid fence in the chat view. The source stays in the fragment, so a viewer that blocks scripts or the
# import (CSP, offline) still shows it as source. esm.sh is on the Claude desktop widget's allowlist. A fixed light theme
# on a white card keeps every diagram readable in light and dark mode, whatever fill colours the diagram sets.
MERMAID_SCRIPT = r"""<script type="module">
const figs = [...document.querySelectorAll("figure.mermaid-src")];
const mark = (f, text) => { f.querySelector("figcaption").textContent = text; };
try {
  const { default: mermaid } = await import("https://esm.sh/mermaid@11/dist/mermaid.esm.min.mjs");
  mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "base", fontFamily: "sans-serif",
    themeVariables: { darkMode: false, fontSize: "13px", fontFamily: "sans-serif", textColor: "#1e293b", lineColor: "#475569" } });
  let n = 0;
  for (const f of figs) {
    try {
      const { svg } = await mermaid.render("sdd-mmd-" + n++, f.querySelector("code").textContent);
      const box = document.createElement("div");
      box.className = "mermaid-drawn";
      box.innerHTML = svg;
      f.querySelector("pre").replaceWith(box);
      mark(f, "Diagram");
    } catch (e) { mark(f, "Diagram (Mermaid source; could not be drawn here: " + String(e.message || e).split("\n")[0] + ")"); }
  }
} catch (e) { figs.forEach(f => mark(f, "Diagram (Mermaid source; the drawing library did not load)")); }
</script>
"""

def with_mermaid(body: str) -> str:
    """The fragment body plus the drawing script, only when it holds a Mermaid fence."""
    return body + MERMAID_SCRIPT if 'class="mermaid-src"' in body else body

def html_fragment(title: str, page: str, tab_id: str, tab: dict, base: Path, glance_only: bool = False) -> str:
    status = (tab["status"] or "unknown").lower()
    cls = STATUS_CLASS.get(status, "wait")
    glance = md_to_html(tab["glance"] or [])
    report = md_to_html(tab["report"] or []) if tab["report"] and not glance_only else ""
    detail = '<details class="report"><summary>Detailed report</summary>%s</details>' % report if report.strip() else ""
    body = ('<header class="tabhead"><span class="crumb">%s</span><span class="tabname">%s</span>'
            '<span class="chip %s">%s</span></header>\n<section class="glance">%s</section>\n%s\n'
            '<p class="src">Source: <code>%s#%s</code></p>') % (
        htmllib.escape(title), TAB_NAMES[tab_id], cls, htmllib.escape(status), glance, detail,
        htmllib.escape(page), tab_id)
    return with_mermaid(embed_assets("<style>%s</style>\n<div class=\"sdd\">\n%s\n</div>\n" % (CSS_FILE.read_text(encoding="utf-8"), body), base))

PROPOSAL_TABS = ("design", "spec", "arch")  # the three tabs a single approval covers

def split_gate(glance):
    """(glance lines without the **Gate:** line, the gate line or None)."""
    kept = [l for l in glance if not l.startswith("**Gate:**")]
    gates = [l for l in glance if l.startswith("**Gate:**")]
    return kept, (gates[0] if gates else None)

def proposal_label(tab_ids) -> str:
    """'Proposal: design, spec and architecture' for a full page; 'Mini proposal: design and spec' for a mini page."""
    names = [TAB_NAMES[t].lower() for t in tab_ids]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return ("Proposal: " if tuple(tab_ids) == PROPOSAL_TABS else "Mini proposal: ") + joined

def proposal_fragment(title: str, page: str, tabs: dict, base: Path, tab_ids=PROPOSAL_TABS) -> str:
    """One chat view of the whole proposal: the glances of the proposal tabs, then Design's single gate."""
    sections, gate = [], None
    for tid in tab_ids:
        tab = tabs[tid]
        glance, found = split_gate(tab["glance"] or [])
        if tid == "design":
            gate = found
        status = (tab["status"] or "unknown").lower()
        sections.append('<header class="tabhead"><span class="tabname">%s</span><span class="chip %s">%s</span></header>\n'
                        '<section class="glance">%s</section>' % (
                            TAB_NAMES[tid], STATUS_CLASS.get(status, "wait"), htmllib.escape(status), md_to_html(glance)))
    tail = md_to_html([gate]) if gate else ""
    sources = ", ".join("<code>%s#%s</code>" % (htmllib.escape(page) if i == 0 else "", t) for i, t in enumerate(tab_ids))
    body = ('<header class="tabhead"><span class="crumb">%s</span><span class="tabname">%s</span></header>\n%s\n%s\n'
            '<p class="src">Source: %s</p>') % (htmllib.escape(title), proposal_label(tab_ids), "\n".join(sections), tail,
                                                sources)
    return with_mermaid(embed_assets("<style>%s</style>\n<div class=\"sdd\">\n%s\n</div>\n" % (CSS_FILE.read_text(encoding="utf-8"), body), base))

def proposal_markdown(title: str, page: str, tabs: dict, tab_ids=PROPOSAL_TABS) -> str:
    parts, gate = ["**%s** (%s)" % (proposal_label(tab_ids), title)], None
    for tid in tab_ids:
        tab = tabs[tid]
        glance, found = split_gate(tab["glance"] or [])
        if tid == "design":
            gate = found
        parts.append("## %s (%s)\n\n%s" % (TAB_NAMES[tid], tab["status"] or "unknown",
                                           "\n".join(strip_raw_html(glance)).strip()))
    if gate:
        parts.append(gate)
    parts.append("Detailed reports: %s" % page)
    return "\n\n".join(parts) + "\n"

def markdown_view(title: str, page: str, tab_id: str, tab: dict) -> str:
    status = tab["status"] or "unknown"
    text = "\n".join(strip_raw_html(tab["glance"] or [])).strip()
    return "**%s tab: %s** (%s)\n\n%s\n\nDetailed report: %s#%s\n" % (
        TAB_NAMES[tab_id], status, title, text, page, tab_id)
