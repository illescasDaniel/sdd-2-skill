#!/usr/bin/env python3
"""Drive FigCraft (the open-source native design app) from the shell, headless (standard library only).

  figcraft.py locate
  figcraft.py serve
  figcraft.py mcp-config --root DIR [--host claude|codex|json]
  figcraft.py call STEPS.json --root DIR [--read-root DIR]... [--attach PORT] [--keep-going]
  figcraft.py audit DESIGN.figcraft [--fail-on high|medium|low]
  figcraft.py export DESIGN.figcraft --out DIR [--scale N]
  figcraft.py compare DESIGN.figcraft --frame NAME [--image CAPTURE.png]
  figcraft.py check PAGE.md

locate      Print the FigCraft CLI this script uses and its version. Order: $FIGCRAFT_CLI (a figcraft-cli binary or
            a FigCraft AppImage), figcraft-cli on PATH, then ~/Applications, ~/.local/bin, /opt and /usr/local/bin
            for figcraft*.AppImage (the AppImage runs its bundled CLI with its first argument `cli`).
serve       Run FigCraft's headless MCP server on this process's stdin and stdout, confined to <project>/sdd (the
            project is $CLAUDE_PROJECT_DIR, else the current folder). The Claude Code plugin starts it this way.
mcp-config  Print (never write) the commands that register FigCraft's headless MCP server with an agent host,
            confined to DIR for reading and writing.
call        Start one headless MCP session (`figcraft-cli mcp --headless`) confined to --root, run the tool calls in
            STEPS.json in order, print one JSON line per step and save image results. STEPS.json is a JSON array of
            {"tool": name, "args": {...}, "save": "shot.png"?}. --attach PORT drives a running app started with
            `figcraft --control PORT` instead, so the user watches the canvas (headed).
audit       Run FigCraft's design review (design.audit, every page) and print the findings. Exit 1 when a finding
            is at or above --fail-on (default high).
export      Export every top-level frame of every page to DIR/<frame-slug>.png and write DIR/manifest.json (frame,
            page, node id, size, PNG sha256, design file sha256, FigCraft version). Uses the built-in fonts only,
            so exports match on every machine.
compare     Compare a capture of the built screen with a design frame (FigCraft's compare_design) and print the
            differences. Exit 1 when any layer differs. Without --image, print the frame's size: the viewport to
            capture at.
check       Read the Design tab of PAGE.md: its `**Design file:**` line (the .figcraft path, relative to the page)
            and its frame table (a `Frame` column with names in backticks, an optional `Node` column, a `Scenario`
            column). Report frames missing from the design file, frames the table does not list, rows without a
            scenario, and, once Design is approved, frames without an export and a design file that changed since
            the export (manifest sha256).

Exit status: 0 ok; 1 a step, finding or check failed; 2 wrong usage; 3 FigCraft CLI not found.
"""

import argparse
import base64
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TIMEOUT = 120  # seconds for one CLI run or one MCP request
SEVERITY = {"low": 1, "medium": 2, "high": 3}
APPIMAGE_DIRS = ("~/Applications", "~/.local/bin", "/opt", "/usr/local/bin")
PROTOCOL = "2025-06-18"


class NotFound(Exception):
    pass


def slug(name: str) -> str:
    """Frame name to file name: 'Report / too many rows' -> 'report-too-many-rows'."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "frame"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli_command(env=None) -> list:
    """The argv prefix that runs figcraft-cli."""
    env = os.environ if env is None else env
    explicit = (env.get("FIGCRAFT_CLI") or "").strip()
    if explicit.startswith("${"):  # an unset plugin option arrives unexpanded
        explicit = ""
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise NotFound("FIGCRAFT_CLI=%s is not a file" % explicit)
        return [str(path), "cli"] if path.name.lower().endswith(".appimage") else [str(path)]
    found = shutil.which("figcraft-cli", path=env.get("PATH"))
    if found:
        return [found]
    for folder in APPIMAGE_DIRS:
        folder = folder.replace("~", env.get("HOME", "~"), 1)
        hits = sorted(glob.glob(os.path.join(folder, "[Ff]ig[Cc]raft*.AppImage")))
        if hits:
            return [hits[-1], "cli"]
    raise NotFound("FigCraft CLI not found: set FIGCRAFT_CLI to figcraft-cli or the FigCraft AppImage, or put "
                   "figcraft-cli on PATH (install FigCraft from its GitHub releases)")


def run_cli(cli, args, check=True):
    proc = subprocess.run(cli + args, capture_output=True, text=True, timeout=TIMEOUT)
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()[:500]
        raise RuntimeError("figcraft-cli %s failed (%d): %s" % (args[0], proc.returncode, detail))
    return proc


def info(cli, design: Path) -> dict:
    return json.loads(run_cli(cli, ["info", "--json", "--no-system-fonts", str(design)]).stdout)


def frames_of(doc: dict):
    for page in doc.get("pages", []):
        for frame in page.get("frames", []):
            yield page.get("name", ""), frame


def run_script(cli, design: Path, commands: list) -> list:
    """Run engine commands on the design headless; without --out nothing is written back."""
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "script.json"
        script.write_text(json.dumps(commands), encoding="utf-8")
        proc = run_cli(cli, ["run", "--no-system-fonts", str(script), "--in", str(design)], check=False)
    results = [json.loads(line) for line in proc.stdout.splitlines() if line.strip().startswith("{")]
    if proc.returncode != 0 and not results:
        raise RuntimeError("figcraft-cli run failed (%d): %s" % (proc.returncode, proc.stderr.strip()[:500]))
    return results


class Session:
    """Talks to one FigCraft MCP process through its pipes; replies come back in order."""

    def __init__(self, argv, env=None):
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", env=env)
        assert self.proc.stdin and self.proc.stdout and self.proc.stderr
        self.stdin, self.stdout, self.stderr = self.proc.stdin, self.proc.stdout, self.proc.stderr
        self.next_id = 0
        self.request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                    "clientInfo": {"name": "sdd-2-figcraft", "version": "1"}})
        self.notify("notifications/initialized")

    def notify(self, method):
        self.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.stdin.flush()

    def request(self, method, params):
        self.next_id += 1
        self.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.next_id, "method": method,
                                          "params": params}) + "\n")
        self.stdin.flush()
        while True:
            line = self.stdout.readline()
            if not line:
                raise RuntimeError("the MCP server stopped: %s" % self.stderr.read().strip()[:500])
            message = json.loads(line)
            if message.get("id") == self.next_id:
                if "error" in message:
                    raise RuntimeError(message["error"].get("message", str(message["error"])))
                return message.get("result", {})

    def call(self, tool, args):
        return self.request("tools/call", {"name": tool, "arguments": args})

    def close(self):
        try:
            self.stdin.close()
            self.proc.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()


def mcp_argv(cli, roots, read_roots=(), attach=None):
    if attach:
        return cli + ["mcp", "--attach", str(attach)]
    argv = cli + ["mcp", "--headless", "--no-system-fonts"]
    for root in roots:
        argv += ["--automation-read-root", root, "--automation-write-root", root]
    for root in read_roots:
        argv += ["--automation-read-root", root]
    return argv


def serve_argv(cli, env=None):
    """The headless MCP command for the plugin: confined to <project>/sdd, or, before that folder exists, reading the
    project and writing only to a scratch folder (the agent then creates sdd/ and reconnects the server)."""
    env = os.environ if env is None else env
    project = Path(env.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    sdd = project / "sdd"
    if sdd.is_dir():
        return mcp_argv(cli, [str(sdd)]), None
    data = env.get("CLAUDE_PLUGIN_DATA") or os.path.join(env.get("HOME", tempfile.gettempdir()), ".cache", "sdd-2")
    scratch = Path(data) / "figcraft-scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    argv = cli + ["mcp", "--headless", "--no-system-fonts", "--automation-read-root", str(project),
                  "--automation-read-root", str(scratch), "--automation-write-root", str(scratch)]
    note = ("figcraft: %s does not exist, so FigCraft may read the project but write only to %s. Create sdd/ and "
            "reconnect this MCP server (/mcp) to design there." % (sdd, scratch))
    return argv, note


def split_result(result, save=None):
    """(text, saved image path or None) from a tools/call result."""
    texts, image = [], None
    for part in result.get("content", []):
        if part.get("type") == "text":
            texts.append(part["text"])
        elif part.get("type") == "image" and save:
            Path(save).write_bytes(base64.b64decode(part["data"]))
            image = str(Path(save).resolve())
    return "\n".join(texts), image


def cmd_locate(_args):
    cli = cli_command()
    version = run_cli(cli, ["--version"]).stdout.strip()
    print(" ".join(cli))
    print(version)
    return 0


def cmd_mcp_config(args):
    cli = cli_command()
    root = str(Path(args.root).resolve())
    argv = mcp_argv(cli, [root])
    quoted = " ".join(_quote(a) for a in argv)
    if args.host == "claude":
        print("claude mcp add figcraft -- %s" % quoted)
    elif args.host == "codex":
        print("codex mcp add figcraft -- %s" % quoted)
    else:
        print(json.dumps({"mcpServers": {"figcraft": {"command": argv[0], "args": argv[1:]}}}, indent=2))
    return 0


def _quote(arg):
    return arg if re.fullmatch(r"[\w@%+=:,./-]+", arg) else "'" + arg.replace("'", "'\\''") + "'"


def cmd_serve(_args):
    argv, note = serve_argv(cli_command())
    if note:
        print(note, file=sys.stderr)
    sys.stderr.flush()
    try:  # FigCraft's MCP server inherits this process's stdin and stdout; no shell
        return subprocess.run(argv, check=False).returncode
    except KeyboardInterrupt:
        return 130


def cmd_call(args):
    steps = json.loads(Path(args.steps).read_text(encoding="utf-8"))
    if not isinstance(steps, list) or not all(isinstance(s, dict) and "tool" in s for s in steps):
        print("figcraft: STEPS.json must be a JSON array of {\"tool\": ..., \"args\": {...}}", file=sys.stderr)
        return 2
    for folder in [*args.root, *args.read_root]:
        if not Path(folder).is_dir():
            print("figcraft: %s is not a folder (FigCraft needs existing roots)" % folder, file=sys.stderr)
            return 2
    if not args.attach and not args.root:
        print("figcraft: give --root DIR (the folder FigCraft may read and write) or --attach PORT", file=sys.stderr)
        return 2
    cli = cli_command()
    roots = [str(Path(r).resolve()) for r in args.root]
    session = Session(mcp_argv(cli, roots, [str(Path(r).resolve()) for r in args.read_root], args.attach))
    failed = 0
    try:
        for number, step in enumerate(steps):
            try:
                result = session.call(step["tool"], step.get("args", {}))
                text, image = split_result(result, step.get("save"))
                ok = not result.get("isError")
            except RuntimeError as exc:
                text, image, ok = str(exc), None, False
            line = {"step": number, "tool": step["tool"], "ok": ok, "text": text}
            if image:
                line["image"] = image
            print(json.dumps(line, ensure_ascii=False))
            if not ok:
                failed += 1
                if not args.keep_going:
                    break
    finally:
        session.close()
    return 1 if failed else 0


def cmd_audit(args):
    cli = cli_command()
    design = Path(args.design)
    results = run_script(cli, design, [{"command": "design.audit", "params": {"scope": "document"}}])
    if not results or not results[0].get("ok"):
        print("figcraft: design.audit failed: %s" % (results[0] if results else "no result"), file=sys.stderr)
        return 1
    report = results[0]["result"]
    limit = SEVERITY[args.fail_on]
    blocking = 0
    for finding in report.get("findings", []):
        mark = "error" if SEVERITY.get(finding.get("severity"), 0) >= limit else "warning"
        blocking += mark == "error"
        fix = " (fixable: run design.fix)" if finding.get("fixable") else ""
        print("%s: [%s %s] %s: %s%s" % (mark, finding.get("severity"), finding.get("rule"), finding.get("path"),
                                        finding.get("message"), fix))
    counts = report.get("counts", {})
    print("%s: score %s, %d high, %d medium, %d low" % (
        design, report.get("score"), counts.get("high", 0), counts.get("medium", 0), counts.get("low", 0)))
    return 1 if blocking else 0


def cmd_export(args):
    cli = cli_command()
    design = Path(args.design)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    doc = info(cli, design)
    version = run_cli(cli, ["--version"]).stdout.strip()
    entries, seen = [], {}
    for page, frame in frames_of(doc):
        name = slug(frame["name"])
        if name in seen:
            print("figcraft: frames %r and %r both export as %s.png; rename one" % (seen[name], frame["name"], name),
                  file=sys.stderr)
            return 1
        seen[name] = frame["name"]
        png = out / (name + ".png")
        run_cli(cli, ["export", "--no-system-fonts", str(design), "--page", page, "--node", str(frame["id"]),
                      "--scale", str(args.scale), "--out", str(png)])
        entries.append({"frame": frame["name"], "page": page, "node": frame["id"], "width": frame["width"],
                        "height": frame["height"], "file": png.name, "sha256": sha256(png)})
        print(png)
    manifest = {"design": design.name, "design_sha256": sha256(design), "figcraft": version, "scale": args.scale,
                "frames": entries}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(out / "manifest.json")
    return 0


def cmd_compare(args):
    cli = cli_command()
    design = Path(args.design).resolve()
    doc = info(cli, design)
    frames = [f for _, f in frames_of(doc) if f["name"] == args.frame]
    if not frames:
        print("figcraft: no top-level frame named %r in %s" % (args.frame, design), file=sys.stderr)
        return 1
    ids = [frames[0]["id"]]
    if not args.image:
        print("viewport: %dx%d (capture the built screen at this size in CSS pixels, then pass it with --image)"
              % (frames[0]["width"], frames[0]["height"]))
        return 0
    image = Path(args.image).resolve()
    with tempfile.TemporaryDirectory() as scratch:
        roots = [scratch]
        session = Session(mcp_argv(cli, roots, [str(design.parent), str(image.parent)]))
        try:
            session.call("open_file", {"path": str(design)})
            result = session.call("compare_design", {"id": ids[0], "image": str(image)})
        finally:
            session.close()
    text, _ = split_result(result)
    if result.get("isError"):
        print("figcraft: compare failed: %s" % text, file=sys.stderr)
        return 1
    report = json.loads(text)
    for diff in report.get("differences", []):
        print("differs: %s %s (%s%%), expected %s, got %s%s" % (
            diff.get("kind"), diff.get("name"), diff.get("percent"), diff.get("expected"), diff.get("actual"),
            ", offset %s" % diff["offset"] if diff.get("offset") else ""))
    print("%s vs %s: %s%% changed, %d layer(s) differ" % (
        args.frame, image.name, report.get("changedPercent"), len(report.get("differences", []))))
    return 1 if report.get("differences") else 0


# --- check: the page's Design tab against the design file and its exports -------------------------------------

def design_section(text: str):
    """(status, design-tab lines) of the page, ignoring fenced code."""
    lines, inside, fence = [], False, None
    for line in text.split("\n"):
        stripped = line.strip()
        if fence:
            fence = None if stripped.startswith(fence) else fence
        elif stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
        elif re.match(r"^##\s+", line):
            inside = re.match(r"^##\s+design\s*$", line, re.I) is not None
            continue
        if inside:
            lines.append(line)
    status = next((m.group(1).strip().lower() for m in (re.match(r"^>\s*status:\s*(.+)$", l, re.I) for l in lines)
                   if m), "")
    return status, lines


def frame_table(lines):
    """Rows of the first pipe table whose header has a Frame column: [{'frame', 'node', 'scenario'}]."""
    rows, header = [], None
    for line in lines:
        if not line.startswith("|"):
            if rows:
                break
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            lowered = [c.lower() for c in cells]
            if lowered and lowered[0].startswith("frame") and any(c.startswith("scenario") for c in lowered):
                header = lowered
            continue
        if re.match(r"^:?-{3,}", cells[0]):
            continue
        row = dict(zip(header, cells))
        name = re.search(r"`([^`]+)`", row.get(header[0], ""))
        rows.append({"frame": name.group(1) if name else row.get(header[0], ""),
                     "node": next((v for k, v in row.items() if k.startswith("node")), ""),
                     "scenario": next((v for k, v in row.items() if k.startswith("scenario")), "")})
    return rows


def design_file(lines, page: Path):
    for line in lines:
        if line.startswith("**Design file:**"):
            m = re.search(r"\(([^)\s]+\.figcraft)\)|`([^`]+\.figcraft)`", line)
            if m:
                return (page.parent / (m.group(1) or m.group(2))).resolve(), line
            return None, line
    return None, None


def cmd_check(args):
    page = Path(args.page)
    text = page.read_text(encoding="utf-8")
    status, lines = design_section(text)
    errs, warns = [], []
    if not lines:
        print("figcraft: %s has no '## Design' section" % page, file=sys.stderr)
        return 1
    design, line = design_file(lines, page)
    if line is None:
        print("%s: no '**Design file:**' line; nothing to check (a feature without UI says '**UI design:** N/A')" % page)
        return 0
    if design is None:
        errs.append("the **Design file:** line names no .figcraft file in backticks or a link")
    elif not design.is_file():
        errs.append("design file %s not found (paths are relative to the page)" % design)
    rows = frame_table(lines)
    if not rows:
        errs.append("no frame table in Design (a table whose first column is Frame and that has a Scenario column)")
    for row in rows:
        if not re.search(r"\bS\d+\b", row["scenario"]):
            errs.append("frame %r has no scenario (S1, S2, ...) in the table" % row["frame"])
    if errs or design is None:
        return report(page, errs, warns)
    cli = cli_command()
    doc = info(cli, design)
    actual = {f["name"]: f for _, f in frames_of(doc)}
    for row in rows:
        frame = actual.get(row["frame"])
        if frame is None:
            errs.append("frame %r is in the page but not in %s" % (row["frame"], design.name))
        elif re.fullmatch(r"`?\d+`?", row["node"]) and int(row["node"].strip("`")) != frame["id"]:
            errs.append("frame %r has node %s in the design file, the page says %s"
                        % (row["frame"], frame["id"], row["node"]))
    labels = {}
    results = run_script(cli, design, [{"command": "annotation.list", "params": {"page": "all"}}])
    if results and results[0].get("ok"):
        for note in results[0]["result"].get("annotations", []):
            labels.setdefault(note.get("name"), set()).update(re.findall(r"\b[SF]\d+\b", note.get("label") or ""))
    for row in rows:
        page_ids = set(re.findall(r"\b[SF]\d+\b", row["scenario"]))
        if row["frame"] in actual and labels.get(row["frame"], set()) != page_ids:
            warns.append("frame %r is annotated %s in the design file but the page says %s" % (
                row["frame"], ", ".join(sorted(labels.get(row["frame"], ()))) or "nothing", ", ".join(sorted(page_ids))))
    listed = {r["frame"] for r in rows}
    for name in actual:
        if name not in listed:
            warns.append("frame %r is in %s but not in the page's frame table" % (name, design.name))
    if status == "approved":
        exports = page.parent / "assets" / page.stem / "design"
        manifest_path = exports / "manifest.json"
        if not manifest_path.is_file():
            errs.append("Design is approved but %s is missing: run figcraft.py export" % manifest_path)
        else:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("design_sha256") != sha256(design):
                errs.append("the design file changed after the approved export (sha256 differs from manifest.json): "
                            "an approved design is not edited during the build; reopen the proposal")
            short = manifest.get("design_sha256", "")[:12]
            if short and short not in line:
                warns.append("the **Design file:** line does not record the approved sha256 %s" % short)
        for row in rows:
            png = exports / (slug(row["frame"]) + ".png")
            if not png.is_file():
                errs.append("Design is approved but frame %r has no export %s" % (row["frame"], png))
            elif "](assets/%s/design/%s)" % (page.stem, png.name) not in text:
                warns.append("export %s is not embedded in the page" % png.name)
    return report(page, errs, warns)


def report(page, errs, warns):
    for w in warns:
        print("warning: " + w)
    for e in errs:
        print("error: " + e)
    print("%s: %d error(s), %d warning(s)" % (page, len(errs), len(warns)))
    return 1 if errs else 0


def parser():
    p = argparse.ArgumentParser(prog="figcraft.py", description=(__doc__ or "").split("\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("locate")
    sub.add_parser("serve")
    s = sub.add_parser("mcp-config")
    s.add_argument("--root", required=True)
    s.add_argument("--host", choices=("claude", "codex", "json"), default="claude")
    s = sub.add_parser("call")
    s.add_argument("steps")
    s.add_argument("--root", action="append", default=[])
    s.add_argument("--read-root", action="append", default=[])
    s.add_argument("--attach", type=int)
    s.add_argument("--keep-going", action="store_true")
    s = sub.add_parser("audit")
    s.add_argument("design")
    s.add_argument("--fail-on", choices=tuple(SEVERITY), default="high")
    s = sub.add_parser("export")
    s.add_argument("design")
    s.add_argument("--out", required=True)
    s.add_argument("--scale", type=float, default=1)
    s = sub.add_parser("compare")
    s.add_argument("design")
    s.add_argument("--frame", required=True)
    s.add_argument("--image")
    s = sub.add_parser("check")
    s.add_argument("page")
    return p


COMMANDS = {"locate": cmd_locate, "serve": cmd_serve, "mcp-config": cmd_mcp_config, "call": cmd_call, "audit": cmd_audit,
            "export": cmd_export, "compare": cmd_compare, "check": cmd_check}


def main(argv) -> int:
    try:
        args = parser().parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        return COMMANDS[args.command](args)
    except NotFound as exc:
        print("figcraft: %s" % exc, file=sys.stderr)
        return 3
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print("figcraft: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
