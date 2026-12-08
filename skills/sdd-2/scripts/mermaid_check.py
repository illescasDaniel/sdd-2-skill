#!/usr/bin/env python3
"""Parse every ```mermaid block of a feature page with Mermaid CLI, and optionally write each diagram as an SVG file.

  mermaid_check.py PAGE.md [--out-dir DIR] [--puppeteer-config FILE]

Uses the `mmdc` command from Mermaid CLI (npm install -g @mermaid-js/mermaid-cli) found on PATH. md_view.py --check
only checks that a block opens with a diagram type; this script is the real parser, so a syntax error is found
before the user is asked to approve a diagram that cannot be drawn.

--out-dir DIR: write DIR/<page-name>-<n>.svg for each block (n counts from 1), for opening in a browser or an editor.
--puppeteer-config FILE: passed to mmdc as -p, for a machine where Chromium needs custom launch arguments.

Exit codes: 0 every block parsed; 1 a block failed (or the page has none to check); 2 wrong usage;
3 mmdc is not installed, so nothing was checked (record that as a limitation on the page).
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from md_render import mermaid_blocks  # noqa: E402  (the renderer sits beside this file)

TIMEOUT_SECONDS = 90  # per block; Mermaid CLI starts a headless browser for each run

# Plain SVG text instead of HTML labels: the file then draws in any SVG viewer, not only in a browser
MERMAID_CONFIG = {"htmlLabels": False, "flowchart": {"htmlLabels": False}, "theme": "neutral"}

def take_option(args, name):
    if name not in args:
        return None
    i = args.index(name)
    if i + 1 >= len(args):
        raise ValueError("%s needs a value" % name)
    value = args[i + 1]
    del args[i:i + 2]
    return value

def render_block(mmdc: str, source: str, out_svg: Path, work: Path, puppeteer_config):
    """(ok, message) for one diagram; the SVG lands at out_svg when ok."""
    src = work / "block.mmd"
    src.write_text(source, encoding="utf-8")
    config = work / "mermaid-config.json"
    config.write_text(json.dumps(MERMAID_CONFIG), encoding="utf-8")
    cmd = [mmdc, "-i", str(src), "-o", str(out_svg), "-c", str(config), "--quiet"]
    if puppeteer_config:
        cmd += ["-p", puppeteer_config]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False)
    except subprocess.TimeoutExpired:
        return False, "timed out after %d s" % TIMEOUT_SECONDS
    if done.returncode != 0:
        lines = [l for l in (done.stderr or done.stdout).splitlines() if l.strip()]
        return False, " | ".join(lines[:4]) or "mmdc exited with %d" % done.returncode
    return True, "ok"

def main(argv) -> int:
    args = list(argv)
    try:
        out_dir = take_option(args, "--out-dir")
        puppeteer_config = take_option(args, "--puppeteer-config")
    except ValueError as exc:
        print("mermaid_check: " + str(exc), file=sys.stderr)
        return 2
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    page = Path(args[0])
    try:
        text = page.read_text(encoding="utf-8")
    except OSError as exc:
        print("mermaid_check: cannot read %s: %s" % (page, exc.strerror), file=sys.stderr)
        return 1
    blocks = mermaid_blocks(text.split("\n"))
    if not blocks:
        print("%s: no mermaid blocks to check" % page)
        return 1
    mmdc = shutil.which("mmdc")
    if mmdc is None:
        print("mermaid_check: mmdc not found on PATH, so %d diagram(s) were NOT checked. Install Mermaid CLI "
              "(npm install -g @mermaid-js/mermaid-cli) or record this limitation on the page." % len(blocks),
              file=sys.stderr)
        return 3
    target = Path(out_dir) if out_dir else None
    if target:
        target.mkdir(parents=True, exist_ok=True)
    failed = 0
    with tempfile.TemporaryDirectory(prefix="sdd-mermaid-") as tmp:
        work = Path(tmp)
        for n, (line, source) in enumerate(blocks, 1):
            out_svg = (target or work) / ("%s-%d.svg" % (page.stem, n))
            ok, message = render_block(mmdc, source, out_svg, work, puppeteer_config)
            failed += not ok
            print("block %d (line %d): %s%s" % (n, line, message, " -> %s" % out_svg if ok and target else ""))
    print("%s: %d diagram(s), %d failed" % (page, len(blocks), failed))
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
