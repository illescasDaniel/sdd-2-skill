#!/usr/bin/env python3
"""Render one tab of a Markdown feature page for chat, or check the page's structure (standard library only).

  md_view.py PAGE.md TAB [--format html|md] [--out FILE]
  md_view.py --check PAGE.md

TAB: design, spec, arch, build, verify, appr (aliases: architecture, approvals), or proposal: the Design, Spec and
  Architecture glances in one view, ending with Design's single approval gate (the chat view of the one approval).
  A mini page (frontmatter `sdd-kind: mini`) has Design, Spec, Verify and Approvals; its proposal is Design and Spec.
html (default): a self-contained fragment for an HTML renderer (Claude desktop show_widget, T3 html_render, Codex visualize):
  a header with the tab's status, its "At a glance" open, the detailed report in one <details>, a source line.
  Local images (PNG, JPG, GIF, WEBP, SVG) are embedded inline, so the fragment works without the page's folder.
md: the tab's "At a glance" as Markdown, only for a host with no HTML renderer at all (never Claude desktop, T3 Code or
  Codex, unless their renderer returned an error). Raw HTML blocks (diagrams) become a placeholder.
--out FILE (html only): write the fragment to FILE and print its absolute path. Writing the file is not rendering: pass
  it to the host's renderer.

Subset of Markdown understood: ATX headings, paragraphs, - and 1. lists (nested by indent), GFM pipe tables,
fenced code (a ```mermaid fence is drawn by a script in the fragment, and stays as labelled source if scripts are blocked), > quotes, --- rules, **bold**, *italic*, `code`, [links](url), ![images](path), and raw HTML blocks
(a line starting with <, up to the next blank line) passed through unchanged. Inline <span>, <br>, <kbd>, <sub>,
<sup>, <mark>, <small>, <b>, <i>, <u>, <em>, <strong> and <code> tags are allowed in text. No scripts, no remote assets in the page; the html fragment adds one Mermaid script when the tab has a diagram.

--check: structural lint. Exit 0 with warnings only, 1 on errors, 2 on wrong usage.
"""

import re
import sys
from pathlib import Path

from md_render import (  # noqa: E402  (the renderer sits beside this file)
    FENCE,
    PROPOSAL_TABS,
    TAB_NAMES,
    html_fragment,
    markdown_view,
    proposal_fragment,
    proposal_markdown,
)

TABS = {"design": "design", "spec": "spec", "arch": "arch", "architecture": "arch", "build": "build",
        "verify": "verify", "appr": "appr", "approvals": "appr"}

VIEWS = tuple(TABS) + ("proposal",)

REQUIRED_TABS = ("design", "spec", "arch", "build", "verify", "appr")

# A mini page (frontmatter `sdd-kind: mini`, the sdd-2:minis skill) is a strict subset of the full page: Design and
# Spec (its acceptance checks) form the proposal, Verify holds the quick check and the handoff. Promoting it to a
# full page adds Architecture and Build and drops the kind.
KINDS = ("full", "mini")
MINI_TABS = ("design", "spec", "verify", "appr")
MINI_PROPOSAL_TABS = ("design", "spec")

def page_kind(meta) -> str:
    return (meta.get("sdd-kind") or "full").strip().lower()

def required_tabs(kind: str):
    return MINI_TABS if kind == "mini" else REQUIRED_TABS

def proposal_tabs(kind: str):
    return MINI_PROPOSAL_TABS if kind == "mini" else PROPOSAL_TABS

HTML_LIMIT = 12000  # bytes; the html fragment is copied into a chat widget byte for byte, so keep it this small

# stderr notes for the agent, not the chat: the gate is shown only by the host's renderer call
NEXT_NOTE = ("md_view: next: pass this file to the host's HTML renderer now (Claude desktop: mcp__visualize__show_widget; "
             "T3 Code: html_render; Codex: the visualize path reference); writing the file is not rendering.")
MD_NOTE = ("md_view: note: Markdown is only for a host with no HTML renderer at all; in Claude desktop, T3 Code or Codex "
           "render the html view unless the renderer returned an error you quoted.")

def emit(text: str) -> None:
    buffer = getattr(sys.stdout, "buffer", None)  # a real terminal or pipe; StringIO in tests has no buffer
    if buffer is not None:
        buffer.write(text.encode("utf-8"))
    else:
        sys.stdout.write(text)

def fail(msg: str) -> int:
    print("md_view: " + msg, file=sys.stderr)
    return 1

def fenced_lines(lines):
    """Yield (index, line, fenced); fenced is True for every line inside or on a code fence."""
    fence = None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)
            yield i, line, True
        elif fence is not None:
            if line.strip().startswith(fence) and not line.strip()[len(fence):].strip(fence[0]).strip():
                fence = None
            yield i, line, True
        else:
            yield i, line, False

def unfenced(lines):
    return "\n".join(line for _, line, fenced in fenced_lines(lines) if not fenced)

def split_frontmatter(text: str):
    """(meta, body lines). Frontmatter is optional but must close when opened."""
    lines = text.split("\n")
    meta = {}
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is None:
            raise ValueError("frontmatter starts with --- but never ends with ---")
        for line in lines[1:end]:
            m = re.match(r"^([\w-]+):\s*(.*)$", line)
            if m:
                meta.setdefault(m.group(1).lower(), m.group(2).strip().strip("\"'"))
        lines = lines[end + 1:]
    return meta, lines

def page_title(lines) -> str:
    for _, line, fenced in fenced_lines(lines):
        m = None if fenced else re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            return m.group(1)
    return ""

def split_tabs(lines):
    """Each '## ' section in order: {'name', 'id' (None when unknown), 'lines'}."""
    tabs, cur = [], None
    for _, line, fenced in fenced_lines(lines):
        m = None if fenced else re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            name = m.group(1)
            cur = {"name": name, "id": TABS.get(name.lower()), "lines": []}
            tabs.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    return tabs

def h3_index(lines, title):
    for i, line, fenced in fenced_lines(lines):
        if not fenced and line.strip().lower() == "### " + title.lower():
            return i
    return None

def split_tab(lines):
    """Status, At a glance lines (or None), Detailed report lines (or None), and lines before the glance."""
    status = None
    for line in lines:
        m = re.match(r"^>\s*status:\s*(.+?)\s*$", line, re.I)
        if m:
            status = m.group(1)
            break
    g = h3_index(lines, "At a glance")
    r = h3_index(lines, "Detailed report")
    glance = None
    if g is not None:
        end = r if (r is not None and r > g) else len(lines)
        glance = lines[g + 1:end]
    report = lines[r + 1:] if r is not None else None
    before_end = g if g is not None else (r if r is not None else 0)
    before =[l for l in lines[:before_end] if l.strip() and not re.match(r"^>\s*status:", l, re.I)]
    return {"status": status, "glance": glance, "report": report, "before": before,
            "order_ok": not (g is not None and r is not None and r < g)}

def check(path: Path, text: str) -> int:
    """The page lint lives in md_lint.py (imported here so the command line stays md_view.py --check)."""
    from md_lint import check as lint
    return lint(path, text)

def take_option(args, name):
    if name not in args:
        return None
    i = args.index(name)
    if i + 1 >= len(args):
        raise ValueError("%s needs a value" % name)
    value = args[i + 1]
    del args[i:i + 2]
    return value

def render_proposal(page: Path, lines, fmt, out_file, kind: str = "full") -> int:
    tab_ids = proposal_tabs(kind)
    by_id = {t["id"]: split_tab(t["lines"]) for t in split_tabs(lines) if t["id"] in tab_ids}
    missing = [TAB_NAMES[t] for t in tab_ids if t not in by_id]
    if missing:
        return fail("%s has no '## %s' section" % (page, "', '## ".join(missing)))
    title = page_title(lines) or page.stem
    if fmt == "md":
        emit(proposal_markdown(title, str(page), by_id, tab_ids))
        print(MD_NOTE, file=sys.stderr)
        return 0
    try:
        fragment = proposal_fragment(title, str(page), by_id, page.resolve().parent, tab_ids)
    except ValueError as exc:
        return fail(str(exc))
    size = len(fragment.encode("utf-8"))
    if size > HTML_LIMIT:
        return fail("the proposal view is %d bytes (> %d). Shorten the At a glance sections, or render the tabs one at "
                    "a time (%s) (Design carries the approval gate)." % (size, HTML_LIMIT, ", ".join(tab_ids)))
    if out_file:
        Path(out_file).write_text(fragment, encoding="utf-8")
        print(Path(out_file).resolve())
        print(NEXT_NOTE, file=sys.stderr)
        return 0
    emit(fragment)
    return 0

def main(argv) -> int:
    args = list(argv)
    try:
        fmt = take_option(args, "--format") or "html"
        out_file = take_option(args, "--out")
    except ValueError as exc:
        return fail(str(exc))
    if fmt not in ("html", "md"):
        return fail("--format must be html or md")
    if out_file and fmt != "html":
        return fail("--out works with --format html only")
    do_check = "--check" in args
    args = [a for a in args if a != "--check"]
    if (do_check and len(args) != 1) or (not do_check and len(args) != 2):
        print(__doc__, file=sys.stderr)
        return 2
    page = Path(args[0])
    try:
        text = page.read_text(encoding="utf-8")
    except OSError as exc:
        return fail("cannot read %s: %s" % (page, exc.strerror))
    if do_check:
        return check(page, text)
    tab_id = "proposal" if args[1].lower() == "proposal" else TABS.get(args[1].lower())
    if tab_id is None:
        return fail("unknown tab %s (use one of: %s, proposal)" % (args[1], ", ".join(REQUIRED_TABS)))
    try:
        meta, lines = split_frontmatter(text)
    except ValueError as exc:
        return fail(str(exc))
    if tab_id == "proposal":
        return render_proposal(page, lines, fmt, out_file, page_kind(meta))
    found =[t for t in split_tabs(lines) if t["id"] == tab_id]
    if not found:
        return fail("%s has no '## %s' section" % (page, TAB_NAMES[tab_id]))
    tab = split_tab(found[0]["lines"])
    title = page_title(lines) or page.stem
    try:
        if fmt == "md":
            emit(markdown_view(title, str(page), tab_id, tab))
            print(MD_NOTE, file=sys.stderr)
            return 0
        fragment = html_fragment(title, str(page), tab_id, tab, page.resolve().parent)
        if len(fragment.encode("utf-8")) > HTML_LIMIT:
            # A chat widget must be copied byte for byte; over the limit the full fragment (detailed report,
            # embedded images) is too large to copy reliably. Send the glance only and say what was left out.
            fragment = html_fragment(title, str(page), tab_id, tab, page.resolve().parent, glance_only=True)
            size = len(fragment.encode("utf-8"))
            print("md_view: full html is over %d bytes; emitted the glance only (%d bytes). Left out: the Detailed "
                  "report and embedded images. Open %s for the full page." % (HTML_LIMIT, size, page), file=sys.stderr)
            if size > HTML_LIMIT:
                return fail("even the glance-only html is %d bytes (> %d); shorten the At a glance section"
                            % (size, HTML_LIMIT))
    except ValueError as exc:
        return fail(str(exc))
    if out_file:
        Path(out_file).write_text(fragment, encoding="utf-8")
        print(Path(out_file).resolve())
        print(NEXT_NOTE, file=sys.stderr)
        return 0
    emit(fragment)
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
