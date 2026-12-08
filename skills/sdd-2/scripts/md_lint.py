#!/usr/bin/env python3
"""Structural lint of a Markdown feature page, run as `md_view.py --check PAGE` (standard library only).

Checks frontmatter, tabs, statuses, gates, the mirror between Design, Spec and Architecture, the state required at
approval, Mermaid block headers, and assets (no scripts, no remote resources, no missing local images). A mini page
(`sdd-kind: mini`) needs Design, Spec, Verify and Approvals only, 1 to 7 acceptance checks and a size check line.
Prints warnings and errors; returns 1 when there are errors.
"""

import html as htmllib
import re
from pathlib import Path

from md_render import STATUS_CLASS, TAB_NAMES, mermaid_blocks, mermaid_type
from md_view import KINDS, page_kind, page_title, required_tabs, split_frontmatter, split_tab, split_tabs, unfenced

FEATURE_STATUS = ("in-progress", "paused", "done", "dropped", "superseded")

META_REQUIRED = ("sdd-id", "sdd-summary", "sdd-status", "sdd-updated")

REMOTE_TAG = re.compile(r"<(img|script|iframe|link|source|video|audio|embed|object|image|use)\b[^>]*"
                        r"\b(src|href|srcset|data|xlink:href)\s*=\s*[\"']?(https?:)?//", re.I)

REMOTE_MD_IMG = re.compile(r"!\[[^\]]*\]\(\s*(https?:)?//", re.I)

LOCAL_REFS = (re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)"), re.compile(r'\ssrc="([^"]*)"'))

ID_ATTR = re.compile(r'\sid="([^"]+)"')

FAILURE_ID = re.compile(r"\bF\d+\b")

SCENARIO_ID = re.compile(r"\bS\d+\b")

DESIGN_LINE = re.compile(r"^\*\*(Design file|UI design):\*\*", re.M)

SIZE_CHECK = re.compile(r"^\*\*Size check:\*\*", re.M)

MINI_MAX_CHECKS = 7  # more acceptance checks than this is a full feature (sdd-2), not a mini change

NO_QUESTIONS = re.compile(r"^\W*(none|no open questions)\b", re.I)

PLACEHOLDER = re.compile(r"\{\{[^{}\n]*\}\}")

# Words that promise a quality without a measure. The spec is what the unattended build is judged against, so
# "fast" or "scalable" needs a number (or a named threshold) in the same sentence.
VAGUE = re.compile(r"\b(fast|faster|quick|quickly|slow|scalable|efficient|efficiently|performant|responsive|"
                   r"user-friendly|intuitive|robust|seamless|seamlessly|reasonable|reasonably|lightweight|"
                   r"high[- ]performance|low[- ]latency|as soon as possible|in a timely manner)\b", re.I)

def contract_sentences(text):
    """(line number, sentence) for prose and table cells, without code, quoted copy or Mermaid."""
    for number, line in enumerate(text.split("\n"), 1):
        line = re.sub(r"`[^`]*`", " ", line)
        line = re.sub(r"\"[^\"]*\"|\u201c[^\u201d]*\u201d", " ", line)
        for part in re.split(r"\s*\|\s*|(?<=[.!?;])\s+", line):
            if part.strip():
                yield number, part.strip()

def check_contract_words(seen, approved, errs, warns):
    """{{placeholders}} block the approval; vague quality words without a number are flagged."""
    for tid in ("design", "spec", "arch"):
        if tid not in seen:
            continue
        text = unfenced(seen[tid]["lines"])
        for value in sorted(set(PLACEHOLDER.findall(text))):
            (errs if approved else warns).append(
                "%s: unknown value %s%s" % (TAB_NAMES[tid], value, " in an approved tab; settle it and approve again"
                                             if approved else "; settle it (ask the user) before the approval"))
        if tid != "spec":
            continue
        for _, sentence in contract_sentences(text):
            word = VAGUE.search(sentence)
            if word and not re.search(r"\d", sentence):
                warns.append("Spec: %r has no measure (a number or a named threshold): %s"
                             % (word.group(0), sentence[:90]))

def check_diagrams(lines, errs):
    """Cheap structural check of each ```mermaid block; mermaid_check.py parses them for real."""
    for number, source in mermaid_blocks(lines):
        if not source.strip():
            errs.append("mermaid block at line %d is empty" % number)
        elif mermaid_type(source) is None:
            errs.append("mermaid block at line %d does not start with a diagram type (for example sequenceDiagram, "
                        "flowchart TD, stateDiagram-v2, classDiagram, erDiagram)" % number)

def tab_text(seen, tid):
    return "\n".join(seen[tid]["lines"]) if tid in seen else ""

def open_questions(glance_lines):
    """Item lines under '#### Open questions' in a glance (empty when none, or when the section says so)."""
    items, inside = [], False
    for line in glance_lines:
        if re.match(r"^#{3,6}\s+open questions\s*$", line.strip(), re.I):
            inside = True
        elif inside and (re.match(r"^#{1,6}\s", line.strip()) or line.startswith("**Gate:**")):
            break
        elif inside and line.strip() and not NO_QUESTIONS.match(line.strip()):
            items.append(line.strip())
    return items

SCENARIO_DEF = re.compile(r"^\s*(?:\|\s*|[-*]\s+|#{2,6}\s+)?(?:\*\*)?(S\d+)\b\s*(\([^)]*\))?")

def defined_scenarios(spec_text):
    """Scenario IDs that Spec defines (a table row, bullet, heading or bold line that starts with the ID), plus the
    failure IDs in parentheses after them: "S2 (F1)". A mere mention, such as a traceability row, defines nothing."""
    ids = set()
    for line in spec_text.split("\n"):
        m = SCENARIO_DEF.match(line)
        if m:
            ids.add(m.group(1))
            ids.update(FAILURE_ID.findall(m.group(2) or ""))
    return ids

def check_proposal(seen, errs, warns, kind="full"):
    """The proposal is one approval over Design, Spec and Architecture (Design and Spec on a mini page), so they must
    mirror each other."""
    design = seen.get("design")
    if design is None:
        return
    status = (split_tab(design["lines"])["status"] or "").lower()
    approved = status == "approved"
    problems = errs if approved else warns
    if status.startswith("n/a"):
        return
    check_contract_words(seen, approved, errs, warns)
    spec_ids = defined_scenarios(tab_text(seen, "spec"))
    for fid in sorted(set(FAILURE_ID.findall(tab_text(seen, "design"))), key=lambda x: int(x[1:])):
        if fid not in spec_ids:
            problems.append("mirror: failure %s is in Design but not in Spec; every design failure maps to a scenario" % fid)
    for tid in ("design", "arch", "build", "verify"):
        for sid in sorted(set(SCENARIO_ID.findall(tab_text(seen, tid))), key=lambda x: int(x[1:])):
            if sid not in spec_ids:
                problems.append("mirror: scenario %s is used in %s but not defined in Spec" % (sid, TAB_NAMES[tid]))
    if approved:
        glance = split_tab(design["lines"])["glance"] or []
        for item in open_questions(glance):
            errs.append("Design is approved but an open question remains: %s" % item[:80])
        covered = ("spec", "arch") if kind != "mini" else tuple(t for t in ("spec", "arch") if t in seen)
        for tid in covered:
            other = (split_tab(seen[tid]["lines"])["status"] or "").lower() if tid in seen else ""
            if other not in ("approved", "n/a", "done", "pass"):
                errs.append("Design is approved but %s is '%s': the one approval covers %s"
                            % (TAB_NAMES[tid], other or "missing",
                               "Design and Spec" if kind == "mini" else "Design, Spec and Architecture"))
        rows = [l for l in tab_text(seen, "appr").split("\n") if l.startswith("|") and "(none yet)" not in l
                and not re.match(r"^\|\s*:?-{3,}", l) and not l.lower().startswith("| gate")]
        if not rows:
            errs.append("Design is approved but the Approvals tab has no row for it")
        design_text = tab_text(seen, "design")
        if re.search(r"^\*\*Design file:\*\*", design_text, re.M) and not re.search(r"!\[[^\]]*\]\(", design_text):
            errs.append("Design is approved but embeds no exported frame; export the approved frames "
                        "(figcraft.py export) and embed them with ![frame](assets/<feature>/design/<frame>.png)")
    if kind == "mini":
        check_mini(design, spec_ids, approved, errs, warns)

def check_mini(design, spec_ids, approved, errs, warns):
    """A mini change is small by definition: a size check in the Design glance and 1 to 7 acceptance checks."""
    problems = errs if approved else warns
    glance = "\n".join(split_tab(design["lines"])["glance"] or [])
    if not SIZE_CHECK.search(glance):
        problems.append("mini: the Design At a glance has no '**Size check:** ...' line (the escalation triggers "
                        "answered; any 'yes' means the change belongs in sdd-2)")
    checks = sorted(i for i in spec_ids if i.startswith("S"))
    if not checks:
        problems.append("mini: Spec defines no acceptance check (S1, S2, ...); a mini change needs 1 to %d"
                        % MINI_MAX_CHECKS)
    elif len(checks) > MINI_MAX_CHECKS:
        warns.append("mini: Spec defines %d acceptance checks (more than %d); this is likely a full feature, so "
                     "promote the page to sdd-2" % (len(checks), MINI_MAX_CHECKS))

def check(path: Path, text: str) -> int:
    errs, warns = [], []
    meta, lines = split_frontmatter(text)
    for key in META_REQUIRED:
        if not meta.get(key):
            errs.append("frontmatter has no %s" % key)
    if meta.get("sdd-id") and not re.fullmatch(r"SDD-\d+", meta["sdd-id"]):
        errs.append("sdd-id %s is not SDD-<number>" % meta["sdd-id"])
    if meta.get("sdd-status") and meta["sdd-status"] not in FEATURE_STATUS:
        errs.append("sdd-status %r is not one of %s" % (meta["sdd-status"], ", ".join(FEATURE_STATUS)))
    if meta.get("sdd-updated") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["sdd-updated"]):
        errs.append("sdd-updated %r is not a YYYY-MM-DD date" % meta["sdd-updated"])
    if not page_title(lines):
        errs.append("no '# Title' heading")
    kind = page_kind(meta)
    if kind not in KINDS:
        errs.append("sdd-kind %r is not one of %s" % (kind, ", ".join(KINDS)))
    wanted = required_tabs(kind)

    tabs = split_tabs(lines)
    seen = {}
    for t in tabs:
        if t["id"] is None:
            warns.append("unknown section '## %s' is ignored (use %s)" % (t["name"], ", ".join(TAB_NAMES[x] for x in wanted)))
            continue
        if t["id"] in seen:
            errs.append("tab %s appears twice" % t["id"])
        seen[t["id"]] = t
    for tid in wanted:
        if tid not in seen:
            errs.append("required tab %s is missing (add it with status n/a and a reason; never remove tabs)" % TAB_NAMES[tid])

    for tid, t in seen.items():
        tab = split_tab(t["lines"])
        label = TAB_NAMES[tid]
        if not tab["status"]:
            errs.append("%s: no status line (write '> status: <value>' under the heading)" % label)
        elif tab["status"].lower() not in STATUS_CLASS:
            errs.append("%s: status %r is not in the vocabulary (%s)" % (label, tab["status"], ", ".join(STATUS_CLASS)))
        elif tab["status"].lower() in ("approved", "done", "pass") and re.search(r"\b(TODO|TBD)\b", "\n".join(t["lines"])):
            errs.append("%s is %s but still has TODO/TBD text" % (label, tab["status"]))
        if tab["before"]:
            warns.append("%s: text before '### At a glance' is not shown in chat; move it into the glance or the report" % label)
        if not tab["order_ok"]:
            errs.append("%s: '### Detailed report' comes before '### At a glance'" % label)
        if tab["glance"] is None and tid != "appr":
            errs.append("%s: no '### At a glance' section" % label)
        if tab["report"] is None:
            errs.append("%s: no '### Detailed report' section" % label)
        if tab["glance"] is not None:
            gate_lines = [l for l in tab["glance"] if l.startswith("**Gate:**")]
            if tid in ("design", "verify") and len(gate_lines) != 1:
                errs.append("%s: the At a glance needs exactly one '**Gate:** ...' line (found %d)" % (label, len(gate_lines)))
            elif tid not in ("design", "verify", "appr") and len(gate_lines) > 1:
                errs.append("%s: the At a glance has %d '**Gate:**' lines; only Design (the approval) and Verify (the handoff) "
                            "carry one, the other tabs at most one" % (label, len(gate_lines)))
            glance_text = "\n".join(tab["glance"])
            report_text = "\n".join(tab["report"] or [])
            if tid == "design" and not (tab["status"] or "").lower().startswith("n/a"):
                if not re.search(r"```mermaid|<svg|<img|!\[", glance_text):
                    warns.append("Design: the At a glance has no diagram (a ```mermaid block, an inline SVG or an image); add one, or say why none applies")
                if not DESIGN_LINE.search(report_text):
                    warns.append("Design: the detailed report has no '**Design file:**' line (UI features: the design tool file and frames) "
                                 "or '**UI design:** N/A - reason' line")
            if re.search(r"\bQ\d+\.", report_text) and "questions" not in glance_text:
                warns.append("%s: open questions (Q1, ...) are in the report but not in the At a glance" % label)
        svgs = len(re.findall(r"<svg\b", "\n".join(t["lines"])))
        if svgs > len(re.findall(r"Text equivalent", "\n".join(t["lines"]), re.I)):
            warns.append("%s: a diagram has no 'Text equivalent' paragraph" % label)

    check_diagrams(lines, errs)
    check_proposal(seen, errs, warns, kind)

    raw = unfenced(lines)
    for m in re.finditer(r"<script\b", raw, re.I):
        errs.append("a <script> is not allowed in a Markdown page (no scripts; use the glance text and tables)")
        break
    if REMOTE_TAG.search(raw) or REMOTE_MD_IMG.search(raw):
        errs.append("a remote asset loads from the network; inline it or add the file under assets/")
    if re.search(r"@import|url\(\s*['\"]?(?:https?:)?//", raw, re.I):
        errs.append("remote @import or url() is not allowed")
    for pattern in LOCAL_REFS:
        for m in pattern.finditer(raw):
            ref = htmllib.unescape(m.group(1))
            if re.match(r"(data:|https?:|//|#)", ref, re.I):
                continue
            if not (path.parent / ref).is_file():
                errs.append("image %s not found next to the page" % ref)
    ids = ID_ATTR.findall(" " + raw)
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        errs.append('duplicate id "%s" in the page' % dup)

    for w in warns:
        print("warning: " + w)
    for e in errs:
        print("error: " + e)
    print("%s: %d error(s), %d warning(s)" % (path, len(errs), len(warns)))
    return 1 if errs else 0
