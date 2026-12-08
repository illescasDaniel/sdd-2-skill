---
name: sdd-2
description: 'Use when SDD is adopted for a new or breaking API, command, schema, job, auth or 3+ screens: approve one FigCraft or Mermaid design, spec and architecture, then build test-first. Smaller: sdd-2:minis.'
license: MIT
permissions: [shell, file_read, file_write, env]
metadata:
  author: Daniel Illescas Romero <illescas.daniel@protonmail.com>
  version: "0.4.0"
  tags: [spec-driven-development, markdown, figcraft, design-review, single-approval, experiment]
---

# SDD 2: one approval, then an unattended build (experiment)

## Purpose

Put every decision the user has to make into one approval, then run the rest without them. The user approves one **proposal**: the full design, the full spec and the architecture, which always say the same thing. After that the agent builds test-first and two fresh reviewers check the result against the approved spec. Because nobody is watching the build, the proposal is where the effort goes: the design must be exactly the result the user expects, and the spec must be complete enough that every later check has something to compare against.

**Full or mini.** A change that adds no API, route, command, event or public interface, breaks none, and changes no schema, migration, auth, dependency, job or service and at most 2 screens uses the sibling skill `minis` (`../minis/SKILL.md`, `sdd-2:minis`), unless the user asks for this one. A mini page that outgrows those limits is promoted to this skill.

One Markdown page per feature, `sdd/<feature>.md`, is the source of truth, with tabs **Design, Spec, Architecture, Build, Verify, Approvals**, all present from the start (a tab that does not apply is `n/a` with the reason). Design, Spec and Architecture form the proposal. Approval happens in chat; nothing on the page, such as a checkbox or a status line, counts as approval.

## Instructions

1. **Start.** Read project instructions, existing designs, relevant code and the page's Approvals tab if one exists. Identify the feature, its user outcome and its feature type (UI, backend, CLI, library, jobs, or uses an LLM). Resume at the first unfinished step: no approval row means the proposal is still open.
2. **Draft the proposal.** Copy `assets/feature.md` to `sdd/<feature>.md` and write Design, Spec and Architecture together, following `references/workflow.md` and `references/spec-contents.md`. For UI changes, start a FigCraft proposal with `figcraft.py propose <feature>` and design every new or changed screen and state on its branch, headless by default (`references/design-tool.md`). For system changes, draw Mermaid diagrams, choosing every diagram type the change needs (`references/design-visuals.md`).
3. **Present and iterate.** Run `md_view.py --check` (and, for UI, `figcraft.py audit` and `figcraft.py check`), then render the `proposal` view: a summary of the spec, the open questions with a recommended answer each, the design so far and the architecture. Each round of feedback changes the design (the FigCraft file for UI) and the three tabs in the same turn, then renders again. Repeat until no open question is left and the user agrees.
4. **Approve once.** When the user approves, record it in the Approvals tab, set Design, Spec and Architecture to `approved`, and snapshot the design: `figcraft.py export`, embed the frames, record the design file's hash (`references/design-tool.md`). From here the user is not asked anything else, except for the stops listed in `references/workflow.md` (Stops).
5. **Build test-first.** Derive tests from the scenarios, watch them fail for the right reason, then implement in small chunks until they and the project's quality gate pass.
6. **Verify.** Spawn two fresh subagents in parallel: `agents/qa-tester.md` uses the running feature without reading any code, and `agents/code-reviewer.md` reads the code and the spec. Triage their findings, fix what holds up (a failing test first), and hand over. One extra round happens only if the user asks for it. For UI, once the user accepts the handoff, merge the proposal into the main design with `figcraft.py merge`; a conflict goes to the user.

Run `md_view.py --check` before every stop and fix each error it reports; for UI, run `figcraft.py check` too.

## Page layout

- Frontmatter: `sdd-id`, `sdd-summary`, `sdd-status`, `sdd-updated`, `sdd-covers`. A project's own index, if it has one, reads these.
- `# Title`, then one `## <Tab>` section per tab.
- Under each tab heading, one line `> status: <value>` (allowed: approved, awaiting approval, in progress, not started, blocked, needs work, n/a, skipped, unavailable, done, pass).
- `### At a glance`: the screenful a reader decides from, short enough that the three proposal glances fit one chat view. Design's glance ends with exactly one `**Gate:**` line, the approval; Verify's glance ends with one, the handoff. Other tabs may have none.
- `### Detailed report`: everything else, including Current system, Alternatives, traceability and "Checks run on this page".

The Spec mirrors the Design: every frame or flow state and every failure ID (`F1`, never renumbered) in Design has a scenario (`S1`, `S2`) in Spec, and Architecture names the files and interfaces that realize them. The lint reports the first gaps; the traceability table in Spec is the mirror.

## Markdown subset

The renderer understands: headings, paragraphs, `-` and `1.` lists (nested by indent), pipe tables, fenced code, `>` quotes, `---`, **bold**, *italic*, inline code in backticks, links and images in standard Markdown syntax, and raw HTML blocks. A fenced block labelled `mermaid` is a diagram: GitHub and IDE previews draw it, and the chat view draws it too (a small script in the HTML fragment loads Mermaid from esm.sh) and falls back to labelled source when scripts are blocked. A raw HTML block starts with a line beginning `<` and ends at the next blank line. Inline `<span>`, `<br>`, `<kbd>`, `<sub>`, `<sup>`, `<mark>`, `<small>`, `<b>`, `<i>`, `<u>`, `<em>`, `<strong>` and `<code>` are allowed in text. No `<script>`, no remote URLs, no CSS `@import` in the page itself; the chat view adds its own Mermaid script.

## Visuals

- **UI:** `sdd/design.figcraft` is the main design, the app as built. Each feature is a proposal, `sdd/design/<feature>.figcraft`: a FigCraft branch of the main design that holds only this feature's changes until it is merged. The page lists the frames the proposal adds or changes (name, change, viewport, scenario) and, at approval, holds PNG exports of them under `sdd/assets/<feature>/design/`, embedded with `![alt text](assets/<feature>/design/<frame>.png)`, relative to `sdd/`. `figcraft.py` starts, builds (through FigCraft's MCP server, headless), reviews, exports, checks and merges it. Details in `references/design-tool.md`.
- **System:** Mermaid blocks in the page: sequence diagrams for interactions and failures, plus flowchart, state, class, ER and C4 diagrams wherever they explain the change. Details and a colour convention in `references/design-visuals.md`.
- `python3 <skill-dir>/scripts/mermaid_check.py sdd/<feature>.md` parses every Mermaid block with Mermaid CLI and can write SVG files (`--out-dir`). Run it when `mmdc` is installed; if it is not, record in "Checks run on this page" that the diagrams were not parsed.

## Rendering in chat

Run the lint before every stop, then render:

```bash
python3 <skill-dir>/scripts/md_view.py --check sdd/<feature>.md
python3 <skill-dir>/scripts/md_view.py sdd/<feature>.md proposal --out /tmp/sdd-<feature>-proposal.html   # the approval view (HTML fragment)
python3 <skill-dir>/scripts/md_view.py sdd/<feature>.md verify --out /tmp/sdd-<feature>-verify.html       # one tab, for the handoff or a request
python3 <skill-dir>/scripts/md_view.py sdd/<feature>.md proposal --format md                              # Markdown, only on a host with no HTML renderer at all
```

The HTML fragment is capped at 12 KB. A single tab over the cap emits the glance only and warns on stderr; the warning names what was left out. The `proposal` view over the cap fails and says so: render `design`, `spec` and `arch` one at a time instead.

- **Render points:** each round of the proposal (first draft and every iteration), the handoff (Verify), any stop that needs the user (render the tab that owns it), and a direct request to show a tab.
- **Host rule:** a host with an HTML renderer (Claude desktop, T3 Code, Codex) always gets the HTML view, never Markdown. Check ToolSearch and the host instructions before deciding a host has none, call the renderer, and use `--format md` only on a host with no HTML renderer at all or after the renderer returned an error that you quote in chat.
- **Rendering means the host's renderer call.** Writing the `--out` file is not rendering. Each proposal round and the handoff end with a visible render call in that turn: `show_widget`, `html_render` or the `visualize` reference below. Only on a host with no HTML renderer at all is it the printed `--format md` output.
- **End-of-stop checklist:** (1) update every tab the change touches, so Design, Spec and Architecture still mirror each other; (2) set each tab's status line; (3) put every check you ran and every limitation in "Checks run on this page"; (4) run `md_view.py --check` until it reports no errors; (5) run `md_view.py ... --out`, pass the file to the host's renderer as below, and stop. On approval, replace the `**Gate:**` text with "Approved <date> (see Approvals)." and fill the Approvals tab.
- **Claude desktop app (Code tab):** load `mcp__visualize__read_me` and `mcp__visualize__show_widget` through ToolSearch if they are deferred, call `read_me` once, then call `show_widget` with the `--out` file's full contents as `widget_code`, byte for byte, and a short snake_case `title`.
- **T3 Code:** find `html_render` (and `html_preview`) through ToolSearch or the tool listing if deferred. Call `html_render` with `path` set to the `--out` file; if it says only full-access threads may pass a path, `Read` the file and pass its contents byte for byte as `html`. Pass `height` (80 to 2000; about 900 without `html_preview`) and a short snake_case `title`.
- **Codex desktop with the `visualize` content reference:** write `--out` to a `.html` file in the thread-scoped visualization directory listed in writable roots (not `/tmp`), and put `visualize{"path":"ABSOLUTE_PATH"}` on its own line in the reply, with the real absolute path. The reference is the renderer; it is not a tool.
- **Other hosts with an HTML chat renderer:** pass the `--out` file's contents to it byte for byte.
- **Hosts with no HTML renderer at all:** print the `--format md` output unedited. A renderer tool that is deferred or not yet loaded is not that case.
- `md_view.py --out` prints a `md_view: next:` reminder on stderr; it is for you, not the chat. Relay only the glance-only warning.
- Deliver the output as is: no paraphrase of the gate line, no summary or hand-written cards in its place.
- **Anti-patterns:** content that exists only in chat (put it in the page first, then render); a design change that updates one tab but not the others; a gate that ends with only a generated file and no render call; writing your own overall verdict (the reviewers' result lines are pasted verbatim); removing or skipping a tab; Markdown (`--format md`) on a host that has an HTML renderer, unless the renderer returned an error you quoted. Progress messages, tool errors and blockers are not reports. A question whose answer changes the design goes into the page first and is re-rendered.

## Workflow

The phase rules, the stops, the verification budget and the Verify and Approvals tabs are in `references/workflow.md`. What a complete spec contains is in `references/spec-contents.md`. Read the phase's rules before starting it. Reviewer context and findings: `references/reviewer-context.md`, `references/finding-resolution.md`. Page lint rules: `references/markdown-page.md`.

## Scripts

| Script | Purpose | Arguments | Exit codes |
|---|---|---|---|
| `scripts/md_view.py` | Renders a tab or the proposal for chat, or lints the page | `PAGE TAB [--format html\|md] [--out FILE]`; `--check PAGE` | 0 ok (warnings only); 1 errors; 2 wrong usage |
| `scripts/figcraft.py` | Drives FigCraft headless: finds its CLI, runs MCP tool calls, audits, exports frames, compares a capture with a frame, checks the page's frame table against the design file, starts a proposal and merges it into the main design | `locate`; `serve` (the plugin's MCP server); `mcp-config --root DIR`; `propose FEATURE`; `call STEPS.json --root DIR [--branch PROPOSAL] [--attach PORT]`; `audit FILE`; `export FILE --out DIR [--all]`; `compare FILE --frame NAME [--image PNG]`; `check PAGE`; `merge PROPOSAL [--resolve KEY=branch\|main] [--dry-run]` | 0 ok; 1 a step, finding or check failed; 2 wrong usage; 3 FigCraft not found |
| `scripts/mermaid_check.py` | Parses each Mermaid block with `mmdc`; optionally writes SVGs | `PAGE [--out-dir DIR] [--puppeteer-config FILE]` | 0 ok; 1 a block failed; 2 wrong usage; 3 `mmdc` not installed |
| `scripts/md_lint.py` | The page lint behind `md_view.py --check`. Not run directly | none | none |
| `scripts/md_render.py` | The Markdown-to-HTML renderer that `md_view.py` imports; its look is in `scripts/md_render.css`. Not run directly | none | none |

Run each script with `python3` through the shell. If the host has a `run_script` tool, you may use it instead.

## Examples

The worked example page is [assets/feature.md](assets/feature.md): a small UI feature with its design frames, a sequence diagram, the full spec and the architecture. The skill's repository has the same feature approved, with its real FigCraft file, the steps that built it and the exported frames, under `examples/csv-export/`.

## Requirements

- Python 3, standard library only.
- FigCraft (its `figcraft-cli`, or the AppImage), for UI features (`references/design-tool.md`); without it, say so at the start.
- Mermaid CLI (`mmdc`), only for `mermaid_check.py`.
- For the two reviewers, a host that can spawn fresh subagents; otherwise they are labelled "not independent".

## Troubleshooting

- `image ... not found next to the page`: image paths are relative to the page's own folder, so write `assets/<feature>/design/<name>.png` for a page at `sdd/<feature>.md`.
- `mermaid block at line N does not start with a diagram type`: the first line of the block must be a diagram keyword such as `sequenceDiagram` or `flowchart TD`.
- `mmdc not found`: install Mermaid CLI or record that the diagrams were not parsed.
- `figcraft: FigCraft CLI not found` (exit 3): install FigCraft or set `FIGCRAFT_CLI` to `figcraft-cli` or the AppImage.
- `automation path rejected ... outside the folders that may be written`: headless FigCraft only touches the `--root` folder; pass `sdd`, and write paths inside it.
- `the design file changed after the approved export`: the approved design was edited; undo the edit, or treat it as a stop that reopens the proposal.
- `the proposal view is N bytes`: shorten the three glances, or render the three tabs one at a time.
- `Design is approved but ...`: the lint found a gap the approval should not have had (an open question, an unapproved Spec or Architecture, a failure missing from the Spec); fix the page, and if the fix changes behaviour, ask the user again.

## Limitations

- Renders only the subset above. Anything else passes through as text. The chat view draws Mermaid in the widget with Mermaid loaded from esm.sh when the host allows scripts and that origin; otherwise it shows the source, and the page and `mermaid_check.py --out-dir` give the drawn version. The 12 KB cap counts the Mermaid source and the drawing script, not the drawn SVG.
- The design is a FigCraft file next to the page, and proposals rely on FigCraft's branch format, which FigCraft does not document; FigCraft is an alpha app, so the PNG exports and their hashes, not the file, are the durable record of what was approved. Headed use and other platforms than Linux were tried only as far as `references/design-tool.md` says.
- The unattended phase, the black-box QA and the read-only reviewer are enforced by instructions, not technically. How isolated QA's temporary copy is depends on the host's sandbox and permission settings.
- No validator proves the feature meets the spec: the reviewers' results are a model's judgement, and a finding is a claim to verify, not a fact.
- `scripts/mermaid_check.py` starts Mermaid CLI, which launches a headless browser, through Python's subprocess module. SkillEvaluator may flag this as a "dangerous code execution" finding (AST4). The command is a fixed argument list with no shell, the only program it starts is `mmdc` found on `PATH`, the input is a temporary file holding the diagram text, and each run has a 90-second timeout. Skip the script if your policy forbids starting a browser. `scripts/figcraft.py` starts the FigCraft CLI the same way (fixed argument lists, no shell, a 120-second timeout per CLI run); `figcraft.py serve` (the plugin's MCP server) runs the same CLI as a child process with this process's input and output; its headless MCP sessions are confined to the root folder given on its command line, and FigCraft refuses paths outside it.
