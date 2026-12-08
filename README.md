<p align="center"><img src="assets/icon.svg" alt="sdd-2 icon: a spec page with a check mark" width="96"></p>

<p align="center"><a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3a3a3a"></a> <a href="docs/evaluation.md"><img alt="SkillEvaluator 1.3.1: quality A, 100/100; Tier 1 and Tier 2 passed" src="https://img.shields.io/badge/SkillEvaluator-A%20100%2F100-2e7d32"></a></p>

# sdd-2

An Agent Skill for spec-driven development with **one approval**. The agent writes a full proposal: the design (UI frames drawn in [FigCraft](https://github.com/storytold/figcraft), Mermaid diagrams for systems), a complete spec and the architecture, all three kept in step. You iterate on it until nothing is open and approve it once. After that the agent builds test-first, two fresh reviewers check the result, it applies one round of fixes and hands over a report.

Everything lives in one Markdown page per feature, `sdd/<feature>.md`, with the design file next to it in `sdd/design/<feature>.figcraft`.

## How it works

<img src="assets/workflow.svg" alt="Workflow: a proposal of design, spec and architecture; one approval, with changes looping back; then unattended: tests first and code, black-box QA and a code and spec review in parallel, one fix round, handoff. The agent stops only for destructive actions, a wrong proposal or a spent budget." width="100%">

| Step | Who | Result |
|---|---|---|
| Proposal | Agent, iterating with you | Design, Spec and Architecture tabs that mirror each other: every frame or flow state and every failure ID maps to a scenario and to the code that builds it |
| Approval | You, once, in chat | An Approvals row; refused by the page lint while an open question remains. UI frames are exported to PNG and the design file's hash is recorded |
| Build | Agent alone | Tests from the scenarios first, then code, until the project's quality gate passes |
| Verify | Two fresh subagents in parallel | A black-box QA tester that uses the running feature and reads no code, and a code and spec reviewer that reads and never runs the app |
| Fix and hand over | Agent | One fix round, test-first; a Verify tab with the reviewers' verdicts verbatim. A second round only if you ask |

The agent stops during the unattended part only for destructive or out-of-sandbox actions, for a proposal that turns out wrong (which reopens the approval), or when a budget is spent.

## Design in FigCraft, headless

FigCraft is an open-source native design app with a CLI and an MCP server. The skill drives it **headless** by default: no window, file access confined to the project's `sdd/` folder.

```bash
python3 skills/sdd-2/scripts/figcraft.py locate                                    # finds figcraft-cli or the AppImage
python3 skills/sdd-2/scripts/figcraft.py call steps.json --root sdd                # MCP tool calls in one headless session
python3 skills/sdd-2/scripts/figcraft.py audit sdd/design/<feature>.figcraft       # FigCraft's design review
python3 skills/sdd-2/scripts/figcraft.py export sdd/design/<feature>.figcraft --out sdd/assets/<feature>/design
python3 skills/sdd-2/scripts/figcraft.py check sdd/<feature>.md                    # page frame table vs design file and exports
```

Installed as a plugin, the same headless server is registered for you (see Quick start); otherwise `figcraft.py mcp-config --root sdd` prints the command that registers it with Claude Code or Codex. If you would rather watch the canvas, start FigCraft with `--control PORT` and let the agent attach to it (`call --attach PORT`). Details, the tool map and what was verified: [design-tool.md](skills/sdd-2/references/design-tool.md).

The [csv-export example](examples/README.md) was built this way: five frames, annotated with their scenarios, audit score 100, exported and checked.

<p><img src="examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows.png" alt="Example frame Report / too many rows: a sales report table with Filters and Export CSV buttons and an amber message 'Narrow the filters to export at most 50 000 rows.'" width="70%"> <img src="examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows-320.png" alt="The same state at 320 px wide, with two table columns" width="20%"></p>

## Quick start

### As a Claude Code plugin (skill and FigCraft MCP server)

The plugin bundles the skill and registers FigCraft's headless MCP server; it ships no binary. Install FigCraft yourself (the Linux AppImage in `~/Applications`, `~/.local/bin`, `/opt` or `/usr/local/bin`, or `figcraft-cli` on `PATH`), then add this repository as a marketplace and install the plugin:

```bash
claude plugin marketplace add /path/to/sdd-2-skill
```

```bash
claude plugin install sdd-2@sdd-2
```

Inside Claude Code the same is `/plugin marketplace add /path/to/sdd-2-skill` and `/plugin install sdd-2@sdd-2`. If FigCraft lives elsewhere, set the plugin option **FigCraft CLI** to the path of `figcraft-cli` or the AppImage.

The server is `figcraft.py serve`. It finds FigCraft and starts it headless with file access confined to the project's `sdd/` folder. In a project with no `sdd/` folder yet it starts with a scratch folder (under the plugin's data folder) as its only write root and says so; create `sdd/` and reconnect with `/mcp` before saving a design. `claude mcp list` shows it as `plugin:sdd-2:figcraft`.

### As a plain skill (any agent)

Copy the skill folder into your agent's skills directory, for example for Claude Code:

```bash
cp -r skills/sdd-2 ~/.claude/skills/
```

The skill then drives FigCraft through `figcraft.py call` with nothing to register.

Either way, ask your agent to use `sdd-2` for a feature. It shows the proposal in chat (an HTML view on hosts that can render one), you answer its open questions, and you reply **approved** when it is right.

## Requirements and limits

- Python 3, standard library only, for the scripts.
- FigCraft 0.20.0 or later for UI features (Linux AppImage tried; macOS and Windows not tried: set `FIGCRAFT_CLI`). Without it the agent says so at the start; a UI proposal then needs your explicit waiver.
- Mermaid CLI (`mmdc`) only for `mermaid_check.py`, which parses the diagrams.
- A host that can spawn fresh subagents for the two reviewers; otherwise their checks are labelled "not independent".
- The unattended phase, black-box QA and read-only review are enforced by instructions, not technically. FigCraft is alpha software; the exported PNGs and their hashes are the durable record of an approved design.
- The chat view is capped at 12 KB, so Mermaid shows as source there; GitHub and IDE previews draw it.

## Evaluation

SkillEvaluator 1.3.1 on version 0.1.0 (8 December 2026): **quality A, 100/100**, Tier 1 passed 12 of 12 (1 N/A), Tier 2 duplicate detection passed. The security scan scored risk 35/100, with seven medium advisories (subprocess use, the unattended build) and no high findings. Tier 3 was not run.

Two behavioural cases each ran once on Claude Haiku 5.5 and once on Opus 5.5, and all graders passed. In the first, the agent drafts the whole proposal and stops once for approval. In the second, an approved page that contradicts itself makes the agent stop and ask instead of building. Black-box QA and the build and review phase have no behavioural cases yet. Details: [docs/evaluation.md](docs/evaluation.md) and [evals/](evals/README.md).

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Offline tests cover the page lint and views (`md_view.py`), the Mermaid helper and `figcraft.py` against a fake FigCraft CLI. When FigCraft is installed, two more tests build the example design headless, audit, export, check and compare it, and confirm that writes outside the root are refused; CI does not install FigCraft, so it skips them.

## More

- [Guide](docs/guide.md): the page, the tabs, the scripts and how the flow came about.
- [The skill itself](skills/sdd-2/SKILL.md).

## License

[MIT](LICENSE).
