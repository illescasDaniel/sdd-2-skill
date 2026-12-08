#!/usr/bin/env python3
"""Drive FigCraft (the open-source native design app) from the shell, headless (standard library only).

  figcraft.py locate
  figcraft.py serve
  figcraft.py mcp-config --root DIR [--host claude|codex|json]
  figcraft.py call STEPS.json --root DIR [--read-root DIR]... [--branch PROPOSAL] [--attach PORT] [--keep-going]
  figcraft.py propose FEATURE [--sdd DIR]
  figcraft.py merge PROPOSAL [--main FILE] [--resolve KEY=branch|main]... [--dry-run]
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
            {"tool": name, "args": {...}, "save": "shot.png"?}; a string "$N" in args is replaced by the id that step N
            returned (for a node.find step, the one layer it matched, or the one whose name is exactly the
            one searched for). --branch PROPOSAL opens the proposal and its branch first, so every edit lands on the branch.
            --attach PORT drives a running app started with `figcraft --control PORT` instead (headed).
propose     Start a feature's design proposal: DIR/design/FEATURE.figcraft, a FigCraft branch named FEATURE of the
            main design DIR/design.figcraft (of an empty file when there is no main design yet). Prints the branch id.
            The main design is not changed.
merge       Merge an accepted proposal's branch into the main design (default: design.figcraft next to the proposal's
            folder) with FigCraft's own three-way merge, so changes made to the main design since the proposal was
            started are kept. Without a main design the proposal's branch becomes it. Conflicts are printed with their
            keys and nothing is written: ask the user which side wins, then pass --resolve KEY=branch|main. The merged
            branch is not kept in the main design; the proposal file stays as the approved record.
audit       Run FigCraft's design review (design.audit, every page) and print the findings. Exit 1 when a finding
            is at or above --fail-on (default high). For a proposal, only the frames it adds or changes (--all for
            the whole design, including findings the main design already had).
export      Export every top-level frame of every page to DIR/<frame-slug>.png and write DIR/manifest.json (frame,
            page, node id, size, PNG sha256, design file sha256, FigCraft version). For a proposal, only the frames
            it adds or changes (--all for every frame). Uses the built-in fonts only, so exports match everywhere.
compare     Compare a capture of the built screen with a design frame (FigCraft's compare_design) and print the
            differences. Exit 1 when any layer differs. Without --image, print the frame's size: the viewport to
            capture at.
A proposal file (one active branch) is read at its branch: audit, export, compare and check see the proposal.

check       Read the Design tab of PAGE.md: its `**Design file:**` line (the .figcraft path, relative to the page)
            and its frame table (a `Frame` column with names in backticks, an optional `Node` column, a `Scenario`
            column). Report frames missing from the design file, frames the table does not list, rows without a
            scenario, edits that landed on the main side of a proposal instead of its branch, and, once Design is
            approved, frames without an export and a design file that changed since the export (manifest sha256).

Exit status: 0 ok; 1 a step, finding or check failed; 2 wrong usage; 3 FigCraft CLI not found.
"""

import argparse
import base64
import contextlib
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TIMEOUT = 120  # seconds for one CLI run or one MCP request
SEVERITY = {"low": 1, "medium": 2, "high": 3}
APPIMAGE_DIRS = ("~/Applications", "~/.local/bin", "/opt", "/usr/local/bin")
PROTOCOL = "2025-06-18"
BRANCH_INDEX = "branches/index.json"
MAX_CLIENT = 2 ** 21 - 1  # node ids are client << 32 | n; this keeps them below 2**53 (safe in JSON and JavaScript)


class NotFound(Exception):
    pass


def slug(name: str) -> str:
    """Frame name to file name: 'Report / too many rows' -> 'report-too-many-rows'."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "frame"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- proposals: a .figcraft file is a zip; a proposal holds the main design plus one FigCraft branch ----------

def read_zip(path: Path) -> dict:
    if not zipfile.is_zipfile(path):
        raise ValueError("%s is not a FigCraft 0.20 file (expected a zip with document.json)" % path)
    with zipfile.ZipFile(path) as z:
        items = {name: z.read(name) for name in z.namelist()}
    if "document.json" not in items:
        raise ValueError("%s has no document.json; is it a .figcraft file?" % path)
    return items


def write_zip(path: Path, items: dict):
    """Write atomically: a partial file never replaces a good one."""
    tmp = path.with_name(path.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items.items():
            z.writestr(name, data)
    os.replace(tmp, path)


def branches(items: dict) -> list:
    return json.loads(items[BRANCH_INDEX]).get("branches", []) if BRANCH_INDEX in items else []


def active_branch(items: dict, path="the file"):
    """The one active branch of a proposal, or None for a plain design file."""
    active = [b for b in branches(items) if b.get("state") == "active"]
    if len(active) > 1:
        raise ValueError("%s has %d active branches; a proposal holds exactly one" % (path, len(active)))
    if active:
        for part in ("base.json", "head.json"):
            if "branches/%s/%s" % (active[0]["id"], part) not in items:
                raise ValueError("%s: branch %s has no %s (unexpected FigCraft file layout)"
                                 % (path, active[0]["id"], part))
    return active[0] if active else None


def _content(data: bytes) -> dict:
    """The design content of a document, without what saving rewrites (its name, the font report)."""
    doc = json.loads(data)
    return {k: doc.get(k) for k in ("pages", "nodes", "styles", "variables")}


def main_side_edited(items: dict, branch: dict) -> bool:
    """True when the proposal's main side no longer equals the branch base: edits that missed the branch."""
    return _content(items["document.json"]) != _content(items["branches/%s/base.json" % branch["id"]])


def node_ids(data: bytes) -> set:
    nodes = json.loads(data).get("nodes", {})
    return {int(k) for k in nodes} if isinstance(nodes, dict) else {int(n["id"]) for n in nodes}


def client_for(feature: str, branch_id: str) -> int:
    """A branch client number of its own, so node ids made on parallel proposals never collide."""
    digest = int(hashlib.sha256(("%s:%s" % (feature, branch_id)).encode()).hexdigest()[:12], 16)
    return 2 + digest % (MAX_CLIENT - 1)


def changed_frames(items: dict, branch: dict) -> set:
    """Ids of the top-level frames the branch added or changed (any layer inside them differs from the base)."""
    base = json.loads(items["branches/%s/base.json" % branch["id"]]).get("nodes", {})
    head = json.loads(items["branches/%s/head.json" % branch["id"]]).get("nodes", {})
    changed = set()
    for node in head.values():
        if node.get("type") != "page":
            continue
        for top in node.get("children", []):
            stack, differs = [top], False
            while stack and not differs:
                key = str(stack.pop())
                differs = base.get(key) != head.get(key)
                stack.extend(head.get(key, {}).get("children", []))
            if differs:
                changed.add(int(top))
    return changed


def proposal_frames(path: Path):
    """For a proposal, the ids of the frames it adds or changes; None for a plain design file."""
    items = read_zip(path) if zipfile.is_zipfile(path) else {}
    branch = active_branch(items, path)
    return None if branch is None else changed_frames(items, branch)


@contextlib.contextmanager
def design_view(path: Path):
    """The file the CLI should read: a proposal's branch head as a temporary design file, else the file itself
    (a file that is not a zip is left for the CLI to judge)."""
    items = read_zip(path) if zipfile.is_zipfile(path) else {}
    branch = active_branch(items, path)
    if branch is None:
        yield path
        return
    with tempfile.TemporaryDirectory() as tmp:
        view = Path(tmp) / path.name
        files = {"document.json": items["branches/%s/head.json" % branch["id"]]}
        files.update({n: d for n, d in items.items() if n.startswith("images/")})
        write_zip(view, files)
        yield view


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
            self.proc.wait()
        for stream in (self.stdout, self.stderr):
            stream.close()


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
    setup = []
    if args.branch:
        proposal = Path(args.branch).resolve()
        branch = active_branch(read_zip(proposal), proposal)
        if branch is None:
            print("figcraft: %s has no active branch; start it with `figcraft.py propose`" % proposal, file=sys.stderr)
            return 2
        setup = [{"tool": "open_file", "args": {"path": str(proposal)}},
                 {"tool": "run_command", "args": {"command": "branch.open", "params": {"id": branch["id"]}}}]
    cli = cli_command()
    roots = [str(Path(r).resolve()) for r in args.root]
    session = Session(mcp_argv(cli, roots, [str(Path(r).resolve()) for r in args.read_root], args.attach))
    failed, ids = 0, {}
    try:
        for number, step in enumerate(setup + steps):
            number -= len(setup)  # setup steps are numbered -2 and -1
            try:
                result = session.call(step["tool"], with_ids(step.get("args", {}), ids))
                text, image = split_result(result, step.get("save"))
                ok = not result.get("isError")
                returned = _json_or_none(text) if ok else None
                if isinstance(returned, dict) and "id" in returned:
                    ids[number] = returned["id"]
                elif isinstance(returned, dict) and isinstance(returned.get("ids"), list):
                    found = exact_match(session, step, returned["ids"])
                    if found is not None:
                        ids[number] = found
            except (RuntimeError, KeyError) as exc:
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


def exact_match(session, step, found):
    """The one layer a node.find step matched: its only result, or the only result whose name equals the
    step's name exactly (node.find matches substrings, so "Report / default" also finds "Report / default / 320")."""
    if len(found) == 1:
        return found[0]
    args = step.get("args", {})
    name = (args.get("params") or {}).get("name") if args.get("command") == "node.find" else None
    if name is None:
        return None
    exact = []
    for node in found:
        result = session.call("get_node", {"id": node})
        info = _json_or_none(result["content"][0].get("text", "")) if result.get("content") else None
        if isinstance(info, dict) and info.get("name") == name:
            exact.append(node)
    return exact[0] if len(exact) == 1 else None


def with_ids(value, ids):
    """Replace every string "$N" in a step's arguments with the id step N returned."""
    if isinstance(value, dict):
        return {k: with_ids(v, ids) for k, v in value.items()}
    if isinstance(value, list):
        return [with_ids(v, ids) for v in value]
    if isinstance(value, str) and re.fullmatch(r"\$\d+", value):
        if int(value[1:]) not in ids:
            raise KeyError("%s: step %s returned no id (or node.find matched more or less than one layer)"
                           % (value, value[1:]))
        return ids[int(value[1:])]
    return value


def _json_or_none(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def headless(cli, root):
    return Session(mcp_argv(cli, [str(Path(root).resolve())]))


def call_ok(session, tool, args):
    """One tool call whose text result is returned; a tool error becomes a RuntimeError."""
    result = session.call(tool, args)
    text, _ = split_result(result)
    if result.get("isError"):
        raise RuntimeError("%s %s: %s" % (tool, args.get("command", ""), text))
    return text


def cmd_propose(args):
    sdd = Path(args.sdd).resolve()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.feature):
        print("figcraft: FEATURE must be a slug (lowercase letters, digits and dashes), like the page name",
              file=sys.stderr)
        return 2
    main_design, out = sdd / "design.figcraft", sdd / "design" / (args.feature + ".figcraft")
    if out.exists():
        print("figcraft: %s already exists; a proposal is started once" % out, file=sys.stderr)
        return 1
    if main_design.exists():
        active = [b for b in branches(read_zip(main_design)) if b.get("state") == "active"]
        if active:
            print("figcraft: %s holds active branches (%s); the main design should hold none"
                  % (main_design, ", ".join(b["name"] for b in active)), file=sys.stderr)
            return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    session = headless(cli_command(), sdd)
    try:
        if main_design.exists():
            call_ok(session, "open_file", {"path": str(main_design)})
        created = json.loads(call_ok(session, "run_command",
                                     {"command": "branch.create", "params": {"name": args.feature}}))
        call_ok(session, "save_file", {"path": str(out)})
    finally:
        session.close()
    items = read_zip(out)
    index = json.loads(items[BRANCH_INDEX])
    for branch in index["branches"]:
        if branch["id"] == created["id"]:
            branch["client"] = client_for(args.feature, branch["id"])
    items[BRANCH_INDEX] = json.dumps(index).encode()
    write_zip(out, items)
    print(json.dumps({"proposal": str(out), "branch": created["id"], "name": args.feature,
                      "main": str(main_design) if main_design.exists() else None,
                      "main_sha256": sha256(main_design) if main_design.exists() else None}))
    print("Edit the branch, never the main side: open_file %s, then run_command branch.open {\"id\": \"%s\"} "
          "(or figcraft.py call STEPS.json --root %s --branch %s)." % (out, created["id"], sdd, out), file=sys.stderr)
    return 0


def cmd_merge(args):
    proposal = Path(args.proposal).resolve()
    main_design = Path(args.main).resolve() if args.main else proposal.parent.parent / "design.figcraft"
    items = read_zip(proposal)
    branch = active_branch(items, proposal)
    if branch is None:
        print("figcraft: %s has no active branch (already merged, or not a proposal)" % proposal, file=sys.stderr)
        return 1
    if main_side_edited(items, branch):
        print("figcraft: the main side of %s was edited, not only its branch; move those edits to the branch "
              "before merging" % proposal, file=sys.stderr)
        return 1
    bid = branch["id"]
    head = items["branches/%s/head.json" % bid]
    used = set(branch.get("headImages", [])) | set(branch.get("baseImages", []))
    if not main_design.exists():
        if args.dry_run:
            print("dry run: %s does not exist; the merge would create it from branch %s" % (main_design, branch["name"]))
            return 0
        files = {"document.json": head}
        files.update({n: d for n, d in items.items() if n.startswith("images/")})
        write_zip(main_design, files)
        print(json.dumps({"main": str(main_design), "created": True, "branch": branch["name"],
                          "main_sha256": sha256(main_design)}))
        return 0
    original = read_zip(main_design)
    if any(b.get("state") == "active" for b in branches(original)):
        print("figcraft: %s holds an active branch; the main design should hold none" % main_design, file=sys.stderr)
        return 1
    added = node_ids(head) - node_ids(items["branches/%s/base.json" % bid])
    in_main = node_ids(original["document.json"])
    clash = sorted(added & in_main)
    if added and added <= in_main:
        print("figcraft: every layer branch %r added is already in %s: this proposal looks merged; nothing to do"
              % (branch["name"], main_design.name))
        return 0
    if clash:
        print("figcraft: node ids %s were made on this proposal's branch and also exist in %s; FigCraft cannot merge "
              "them. Start the proposal again from the current main design (figcraft.py propose) and redo the edits"
              % (", ".join(map(str, clash[:5])), main_design.name), file=sys.stderr)
        return 1
    resolutions = {}
    for item in args.resolve:
        key, _, side = item.rpartition("=")
        if side not in ("branch", "main") or not key:
            print("figcraft: --resolve takes KEY=branch or KEY=main, got %r" % item, file=sys.stderr)
            return 2
        resolutions[key] = side
    injected = dict(original)
    injected.update({n: d for n, d in items.items() if n.startswith("branches/%s/" % bid)})
    injected.update({n: d for n, d in items.items() if n.startswith("images/") and n[7:] in used})
    index = json.loads(original.get(BRANCH_INDEX, b'{"branches": []}'))
    index["branches"] = [*index.get("branches", []), branch]
    injected[BRANCH_INDEX] = json.dumps(index).encode()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / main_design.name
        write_zip(work, injected)
        session = headless(cli_command(), tmp)
        try:
            call_ok(session, "open_file", {"path": str(work)})
            review = json.loads(call_ok(session, "run_command", {"command": "branch.review", "params": {"id": bid}}))
            open_conflicts = [c for c in review.get("conflicts", []) if c.get("key") not in resolutions]
            for kind in ("branch", "main"):
                for layer in review.get(kind, {}).get("layers", []):
                    print("%s: %s %s %r" % ("proposal" if kind == "branch" else "main since", layer.get("change"),
                                            layer.get("type", "").lower(), layer.get("name")))
            for c in review.get("conflicts", []):
                print("conflict %s: %r %s: proposal %r, main %r%s" % (
                    c.get("key"), c.get("name"), c.get("property"), c.get("branch"), c.get("main"),
                    " (resolved: %s)" % resolutions[c["key"]] if c.get("key") in resolutions else ""))
            if open_conflicts:
                print("figcraft: %d conflict(s) without a resolution; nothing was written. Ask the user which side "
                      "wins for each, then rerun with --resolve KEY=branch|main" % len(open_conflicts), file=sys.stderr)
                return 1
            if args.dry_run:
                print("dry run: nothing was written")
                return 0
            params = {"id": bid, "resolutions": resolutions} if resolutions else {"id": bid}
            merged = json.loads(call_ok(session, "run_command", {"command": "branch.merge", "params": params}))
            call_ok(session, "save_file", {"path": str(work)})
        finally:
            session.close()
        result = read_zip(work)
    final = {n: d for n, d in result.items()
             if not n.startswith("branches/") and not (n.startswith("versions/") and n not in original)}
    for kept in (BRANCH_INDEX, "versions/index.json"):
        if kept in original:
            final[kept] = original[kept]
    final.update({n: d for n, d in original.items() if n.startswith("branches/")})
    before = sha256(main_design)
    write_zip(main_design, final)
    print(json.dumps({"main": str(main_design), "branch": branch["name"], "changes": merged.get("changes"),
                      "resolved": len(resolutions), "main_sha256_before": before,
                      "main_sha256": sha256(main_design)}))
    return 0


def cmd_audit(args):
    cli = cli_command()
    design = Path(args.design)
    only = None if args.all else proposal_frames(design)
    if only is not None and not only:
        print("%s: the proposal adds or changes no frame; nothing to audit (--all audits the whole design)" % design)
        return 0
    params = {"scope": "document"} if only is None else {"ids": sorted(only)}
    with design_view(design) as view:
        results = run_script(cli, view, [{"command": "design.audit", "params": params}])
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
    only = None if args.all else proposal_frames(design)
    with design_view(design) as view:
        return _export(cli, design, view, out, args.scale, only)


def _export(cli, design, view, out, scale, only=None):
    doc = info(cli, view)
    version = run_cli(cli, ["--version"]).stdout.strip()
    entries, seen = [], {}
    for page, frame in frames_of(doc):
        if only is not None and frame["id"] not in only:
            continue
        name = slug(frame["name"])
        if name in seen:
            print("figcraft: frames %r and %r both export as %s.png; rename one" % (seen[name], frame["name"], name),
                  file=sys.stderr)
            return 1
        seen[name] = frame["name"]
        png = out / (name + ".png")
        run_cli(cli, ["export", "--no-system-fonts", str(view), "--page", page, "--node", str(frame["id"]),
                      "--scale", str(scale), "--out", str(png)])
        entries.append({"frame": frame["name"], "page": page, "node": frame["id"], "width": frame["width"],
                        "height": frame["height"], "file": png.name, "sha256": sha256(png)})
        print(png)
    manifest = {"design": design.name, "design_sha256": sha256(design), "figcraft": version, "scale": scale,
                "frames_exported": "all" if only is None else "added or changed by the proposal",
                "frames": entries}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(out / "manifest.json")
    return 0


def cmd_compare(args):
    cli = cli_command()
    design = Path(args.design).resolve()
    with design_view(design) as view:
        return _compare(cli, design, view, args)


def _compare(cli, design, view, args):
    doc = info(cli, view)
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
        session = Session(mcp_argv(cli, roots, [str(view.parent), str(image.parent)]))
        try:
            session.call("open_file", {"path": str(view)})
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
    items = read_zip(design) if zipfile.is_zipfile(design) else {}
    branch = active_branch(items, design)
    if branch is not None and main_side_edited(items, branch):
        errs.append("%s: edits landed on the main design side, not on branch %r; open the branch (branch.open) "
                    "before editing, and move those edits there" % (design.name, branch["name"]))
    cli = cli_command()
    with design_view(design) as view:
        doc = info(cli, view)
        results = run_script(cli, view, [{"command": "annotation.list", "params": {"page": "all"}}])
    actual = {f["name"]: f for _, f in frames_of(doc)}
    for row in rows:
        frame = actual.get(row["frame"])
        if frame is None:
            errs.append("frame %r is in the page but not in %s" % (row["frame"], design.name))
        elif re.fullmatch(r"`?\d+`?", row["node"]) and int(row["node"].strip("`")) != frame["id"]:
            errs.append("frame %r has node %s in the design file, the page says %s"
                        % (row["frame"], frame["id"], row["node"]))
    labels = {}
    if results and results[0].get("ok"):
        for note in results[0]["result"].get("annotations", []):
            labels.setdefault(note.get("name"), set()).update(re.findall(r"\b[SF]\d+\b", note.get("label") or ""))
    for row in rows:
        page_ids = set(re.findall(r"\b[SF]\d+\b", row["scenario"]))
        if row["frame"] in actual and labels.get(row["frame"], set()) != page_ids:
            warns.append("frame %r is annotated %s in the design file but the page says %s" % (
                row["frame"], ", ".join(sorted(labels.get(row["frame"], ()))) or "nothing", ", ".join(sorted(page_ids))))
    listed = {r["frame"] for r in rows}
    changed = None if branch is None else changed_frames(items, branch)
    for name, frame in actual.items():
        if name not in listed and (changed is None or frame["id"] in changed):
            warns.append("frame %r is %s %s but not in the page's frame table" % (
                name, "added or changed by" if changed is not None else "in", design.name))
        elif name in listed and changed is not None and frame["id"] not in changed:
            warns.append("frame %r is in the page's frame table but the proposal does not change it" % name)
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
        approved_pngs = {}
        if manifest_path.is_file():
            approved_pngs = {f.get("file"): f.get("sha256") for f in manifest.get("frames", [])}
        for row in rows:
            png = exports / (slug(row["frame"]) + ".png")
            if not png.is_file():
                errs.append("Design is approved but frame %r has no export %s" % (row["frame"], png))
            elif png.name in approved_pngs and approved_pngs[png.name] != sha256(png):
                errs.append("export %s changed after approval (sha256 differs from manifest.json): the exports are "
                            "the record of what was approved; restore them, or reopen the proposal" % png.name)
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
    s.add_argument("--branch")
    s.add_argument("--attach", type=int)
    s.add_argument("--keep-going", action="store_true")
    s = sub.add_parser("propose")
    s.add_argument("feature")
    s.add_argument("--sdd", default="sdd")
    s = sub.add_parser("merge")
    s.add_argument("proposal")
    s.add_argument("--main")
    s.add_argument("--resolve", action="append", default=[])
    s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("audit")
    s.add_argument("design")
    s.add_argument("--fail-on", choices=tuple(SEVERITY), default="high")
    s.add_argument("--all", action="store_true")
    s = sub.add_parser("export")
    s.add_argument("design")
    s.add_argument("--out", required=True)
    s.add_argument("--scale", type=float, default=1)
    s.add_argument("--all", action="store_true")
    s = sub.add_parser("compare")
    s.add_argument("design")
    s.add_argument("--frame", required=True)
    s.add_argument("--image")
    s = sub.add_parser("check")
    s.add_argument("page")
    return p


COMMANDS = {"locate": cmd_locate, "serve": cmd_serve, "mcp-config": cmd_mcp_config, "call": cmd_call, "propose": cmd_propose,
            "merge": cmd_merge, "audit": cmd_audit,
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
