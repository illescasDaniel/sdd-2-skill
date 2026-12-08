# sdd-2 guide

## Origin

sdd-2 started as the experimental Markdown variant of [sdd-html-feature-skill](https://github.com/illescasDaniel/sdd-html-feature-skill) (`sdd-html-feature-beta-md`, branch `claude/sdd-single-phase-design-cffrt3`, commit `444434b`, version 0.3.0). That branch replaced the three approval gates of the HTML skill with one, and by then had little in common with the original, so it moved here under a new name. The first release here, 0.1.0 (version numbers restart because sdd-2 had never been released), adds the FigCraft tooling and the Claude Code plugin: the design procedure was rewritten after trying FigCraft 0.20.0, because the source branch described a different project of the same name (a Figma plugin). 0.2.0 splits the design in two: the app's main design, `sdd/design.figcraft`, and one proposal per feature, `sdd/design/<feature>.figcraft`, a FigCraft branch that is merged into the main design after the handoff.

The rules on spec contents, failure handling, trust boundaries, human checkpoints and subagent cost come from a study guide for the Anthropic Partner Academy CCDV-F course (December 2026); the skill cites it where it is used.

## The flow

| Step | Who | Result |
|---|---|---|
| Proposal | Agent, iterating with you | Design, Spec and Architecture tabs that mirror each other: every frame or flow state and every failure ID maps to a scenario and to the code that builds it |
| Approval | You, once, in chat | An Approvals row; refused by the page lint while an open question remains. UI frames are exported to PNG and the design file's hash is recorded |
| Build | Agent alone | Tests from the scenarios first, then code, until the project's quality gate passes |
| Verify | Two fresh subagents in parallel | A black-box QA tester that uses the running feature and reads no code, and a code and spec reviewer that reads and never runs the app |
| Fix and hand over | Agent | One fix round, test-first; a Verify tab with the reviewers' verdicts verbatim. A second round only if you ask |

During the unattended part the agent stops only for:
- destructive or out-of-sandbox actions;
- a proposal that turns out wrong, which reopens the approval;
- a spent budget.

## Mini changes (`sdd-2:minis`)

For a small or medium change: no new API, route, command, event or public interface and no breaking change to one (a new optional flag or field is fine), no schema or migration, no auth or trust boundary, no new dependency, job or service, at most 2 screens and at most 7 acceptance checks. The agent answers those triggers first (the page's `**Size check:**` line) and switches to the full skill if any fires.

| Step | Who | Result |
|---|---|---|
| Mini proposal | Agent, iterating with you | Design (what changes and why, the changed FigCraft frames on a proposal branch, or one Mermaid diagram) and Spec (1 to 7 Given/When/Then checks, files to touch) |
| Approval | You, once, in chat | An Approvals row; UI frames exported and hashed, as in the full flow |
| Build | Agent alone | A test per check where it can be automated, then code |
| Quick check | One fresh subagent, about 10 minutes | Reads the diff, runs the gate and the change, and for UI compares the build with the frames (`figcraft.py compare`); one fix round |
| Hand over | Agent | Verify tab; after you accept, the proposal is merged into `sdd/design.figcraft` |

The page is `sdd/<change>.md` with `sdd-kind: mini` and four tabs: Design, Spec, Verify, Approvals. It is a subset of the full page, so promoting it means adding Architecture and Build and dropping the kind. Template: [skills/minis/assets/change.md](../skills/minis/assets/change.md). The minis skill uses the scripts in `skills/sdd-2/scripts`.

## The page

One page per feature, `sdd/<feature>.md`, with six tabs as `## ` sections: Design, Spec, Architecture, Build, Verify, Approvals. Each tab has a `> status:` line, an `### At a glance` section (what a reader decides from) and a `### Detailed report`. A tab that does not apply stays, with status `n/a` and the reason.

| Tab | Holds |
|---|---|
| Design | The user outcome, the FigCraft frame table or the Mermaid diagrams, the walkthrough, alternatives, current system, open questions, and the one approval gate |
| Spec | Contracts, Given/When/Then scenarios with stable IDs, success criteria, failure handling, budgets, trust boundary, rollout, autonomy boundary, traceability ([checklist](../skills/sdd-2/references/spec-contents.md)) |
| Architecture | Dependency diagram, interfaces, file plan, test approach |
| Build | Test-first progress and "How to run" for the QA tester |
| Verify | The two reviewers' verdicts verbatim, the findings and what happened to each, and the handoff gate |
| Approvals | Only approvals received in chat |

The template is [skills/sdd-2/assets/feature.md](../skills/sdd-2/assets/feature.md); [examples/csv-export](../examples/README.md) shows the same feature approved.

## Showing the page in chat

`md_view.py` renders a tab, or the `proposal` view (the three proposal glances and the gate), as a self-contained HTML fragment under 12 KB for the host's HTML renderer. A host with an HTML renderer (Claude desktop, T3 Code, Codex) always gets the HTML view, never Markdown. Check ToolSearch and the host instructions before deciding a host has none, call the renderer, and use `--format md` only on a host with no HTML renderer at all or after the renderer returned an error that you quote in chat.

## Checks

| Command | Checks |
|---|---|
| `md_view.py --check PAGE` | Structure, statuses, gates, the mirror between Design, Spec and Architecture (failure and scenario IDs), open questions and `{{unknown values}}` at approval, quality words in Spec with no measure, embedded exports at approval, remote or missing assets |
| `figcraft.py check PAGE` | The Design frame table against the proposal (frames it adds or changes, scenario annotations, edits made on the main side by mistake), and after approval the exports and the hashes of the design file and of every exported PNG |
| `figcraft.py audit FILE` | FigCraft's own design review: spacing grid, radii, type, colour, contrast, copy, naming |
| `mermaid_check.py PAGE` | Parses every Mermaid block with Mermaid CLI; can write SVGs |

## FigCraft modes

- **Headless** (default): `figcraft-cli mcp --headless` with read and write roots. Three ways to use it: the Claude Code plugin, whose `.mcp.json` runs `figcraft.py serve` (root `sdd/` in the project, or a scratch folder until `sdd/` exists); `figcraft.py call` (nothing to register); or registering it in the host with the command `figcraft.py mcp-config` prints.
- **Headed**: start the app with `figcraft --control PORT` and the same roots, then `figcraft.py call ... --attach PORT`. Edits appear live on the canvas; comments can be read with `comment.list`. `--attach` is deprecated in FigCraft 0.20.0 in favour of an ArtCraft Launcher switch that was not tried.

What was verified and what was not is listed in [design-tool.md](../skills/sdd-2/references/design-tool.md).

## Project instructions (AGENTS.md / CLAUDE.md)

To make every agent in a project pick the right size and follow approved pages, add this paragraph (the README carries the same text):

> Use the sdd-2 plugin for every change that alters what users see or get. Use `sdd-2` (full) when a change adds an API endpoint, route, CLI command, event or public interface, breaks an existing one, changes a data schema or migration, touches authentication or another trust boundary, adds a dependency, job or service, or changes more than 2 screens. Use `sdd-2:minis` for anything smaller, such as a new optional flag or field, a copy or layout change or a purely visual tweak, so the main design `sdd/design.figcraft` stays current. Typos, refactors and bug fixes that restore approved behaviour need neither. Pages live in `sdd/<change>.md`: before changing code a page covers (`sdd-covers` in its frontmatter), read it. Do not edit an approved design file in `sdd/design/`, or `sdd/design.figcraft` other than through `figcraft.py merge`, or change approved behaviour without a new approval in chat.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The offline tests cover:
- the page lint and views (`md_view.py`);
- the Mermaid helper;
- `figcraft.py`, run against a fake FigCraft CLI;
- the plugin manifests;
- seeded faults (`tests/test_seeded_faults.py`): the approved example is broken one way at a time (a scenario or failure missing from Spec, an open question or `{{unknown value}}` at approval, no approval row, exports not embedded, and more), and the lint must fail on each.

When FigCraft is installed, more tests run against it:
- They build the example's main design and its proposal headless, then audit, export, check and compare it.
- They merge proposals into the main design, including two parallel ones that conflict, resolved with `--resolve`.
- They start the plugin's MCP server and confirm that writes outside the root are refused.
- They seed faults for `figcraft.py check`: a renamed frame, a frame without a scenario, and a deleted or edited export, design file or manifest.

CI does not install FigCraft, so it skips those tests. Behavioural cases that run a real agent are in [evals/](../evals/README.md).
