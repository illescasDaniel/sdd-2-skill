<p align="center"><img src="assets/icon.svg" alt="sdd-2 icon: a spec page with a check mark" width="96"></p>

<h1 align="center">sdd-2</h1>

<p align="center"><b>Approve once. Then let the agent build.</b><br>Spec-driven development for coding agents, with designs drawn in FigCraft.</p>

<p align="center"><a href="https://github.com/illescasDaniel/sdd-2-skill/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/illescasDaniel/sdd-2-skill/actions/workflows/ci.yml/badge.svg"></a> <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3a3a3a"></a> <a href="docs/install.md"><img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757"></a> <a href="#whats-included"><img alt="Two skills and one MCP server" src="https://img.shields.io/badge/includes-2%20skills%20%2B%201%20MCP%20server-4b5563"></a></p>

First the agent writes the whole proposal: the **design** (UI frames in [FigCraft](https://github.com/storytold/figcraft), Mermaid for systems), the **spec** and the **architecture**, kept in step. You refine it until nothing is open, then approve it **once**. From there the agent works on its own: tests first, then code. Next comes a black-box QA pass and a code review by two fresh subagents, then one round of fixes and a report. It all lives in one Markdown page per feature, `sdd/<feature>.md`.

For smaller changes there is **`sdd-2:minis`**: a short page with only the changed FigCraft frames or one Mermaid diagram and 1 to 7 acceptance checks, one approval, a test-first build and one quick check by a fresh subagent. The main design stays current without the full process.

<img src="assets/workflow.svg" alt="Workflow: a proposal of design, spec and architecture; one approval, with changes looping back; then unattended: tests first and code, black-box QA and a code and spec review in parallel, one fix round, handoff. The agent stops only for destructive actions, a wrong proposal or a spent budget." width="100%">

## Install

In Claude Code, with [FigCraft](https://github.com/storytold/figcraft) installed:

```
/plugin marketplace add illescasDaniel/claude-plugins
/plugin install sdd-2@illescasdaniel
```

Then ask: *"use sdd-2 to add CSV export to the report page"*, or for a small change *"use sdd-2 minis to add a Copy link button"*. Reply **approved** when the proposal is right.

To update to a new version:

```
/plugin marketplace update illescasdaniel
```

It reports "1 plugin bumped" when it updated sdd-2; run `/reload-plugins` or restart the session. If it doesn't update it, run `claude plugin update sdd-2@illescasdaniel` in a shell.

The plugin includes both skills and FigCraft's headless MCP server. To use them as plain skills with any agent, copy `skills/sdd-2` and `skills/minis` into your skills folder, side by side. More options and requirements: [docs/install.md](docs/install.md).

## What's included

| Part | For | Verification |
|---|---|---|
| **`sdd-2`** skill<br>(`sdd-2:sdd-2`) | Features: a new or breaking API, route, command or event, a schema, auth, dependency or job, or more than 2 screens | <a href="docs/evaluation.md#skillevaluator-8-december-2026-version-040"><img alt="SkillEvaluator Tier 1 and Tier 2 passed, quality A 100/100 on 0.4.0" src="https://img.shields.io/badge/SkillEvaluator-A%20100%2F100-2e7d32"></a><br><a href="docs/evaluation.md#behavioural-cases-8-december-2026-version-040"><img alt="claude plugin eval: 9 of 9 runs passed (single-gate, stop-contradiction, mini-escalate)" src="https://img.shields.io/badge/claude%20plugin%20eval-9%2F9%20runs-2e7d32"></a> |
| **`minis`** skill<br>(`sdd-2:minis`) | Small and medium changes that trigger none of the above, such as a new optional flag, a copy change or a visual tweak | <a href="docs/evaluation.md#skillevaluator-8-december-2026-version-040"><img alt="SkillEvaluator Tier 1 and Tier 2 passed, quality A 100/100 on 0.4.0" src="https://img.shields.io/badge/SkillEvaluator-A%20100%2F100-2e7d32"></a><br><a href="docs/evaluation.md#behavioural-cases-8-december-2026-version-040"><img alt="claude plugin eval: 6 of 6 runs passed (mini-gate, mini-build)" src="https://img.shields.io/badge/claude%20plugin%20eval-6%2F6%20runs-2e7d32"></a> |
| **`figcraft`** MCP server<br>(`plugin:sdd-2:figcraft`) | FigCraft headless, confined to the project's `sdd/` folder, for drawing and checking designs | <a href="https://github.com/illescasDaniel/sdd-2-skill/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/illescasDaniel/sdd-2-skill/actions/workflows/ci.yml/badge.svg"></a> tests start the real server, list its tools and check that it refuses writes outside the root; `claude plugin validate` passes |

SkillEvaluator is NVIDIA's static checker for agent skills; the details, the raw reports and what was not checked are in [docs/evaluation.md](docs/evaluation.md). MCP servers have no established equivalent (only assorted third-party scanners), so the server is covered by the tests.

## Use it in your project

Add this paragraph to your project's `AGENTS.md` or `CLAUDE.md`, so every agent picks the right size and respects approved pages:

```markdown
Use the sdd-2 plugin for every change that alters what users see or get. Use `sdd-2` (full) when a change adds an API endpoint, route, CLI command, event or public interface, breaks an existing one, changes a data schema or migration, touches authentication or another trust boundary, adds a dependency, job or service, or changes more than 2 screens. Use `sdd-2:minis` for anything smaller, such as a new optional flag or field, a copy or layout change or a purely visual tweak, so the main design `sdd/design.figcraft` stays current. Typos, refactors and bug fixes that restore approved behaviour need neither. Pages live in `sdd/<change>.md`: before changing code a page covers (`sdd-covers` in its frontmatter), read it. Do not edit an approved design file in `sdd/design/`, or `sdd/design.figcraft` other than through `figcraft.py merge`, or change approved behaviour without a new approval in chat.
```

## Why it's different

- **One checkpoint, where mistakes cost most.** You review the whole proposal before any code exists. After that you are asked nothing, except when an action is destructive, the approved proposal turns out wrong, or a budget runs out.
- **Real designs, not prose.** UI frames are drawn headless in FigCraft, annotated with their scenarios, audited, exported to PNG and hashed at approval. Each feature is a branch of the app's main design, `sdd/design.figcraft`, merged back once you accept the result.
- **Everything traces.** Every frame and failure ID maps to a scenario, and every scenario maps to its tests and code. A lint refuses the approval while Design, Spec and Architecture disagree.
- **Honest verification.** The QA tester only uses the running app and compares it with the approved frames. The reviewer only reads the code. Their verdicts go into the report word for word.

<p align="center"><img src="examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows.png" alt="Example FigCraft frame Report / too many rows: a sales report table with Filters and Export CSV buttons and an amber message 'Narrow the filters to export at most 50 000 rows.'" width="72%"> <img src="examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows-320.png" alt="The same state at 320 px wide, with two table columns" width="20%"><br><sub>Frames from the <a href="examples/README.md">csv-export example</a>, drawn by the agent through FigCraft's MCP server.</sub></p>

## Docs

| | |
|---|---|
| [Install](docs/install.md) | Plugin, plain skill, requirements and limits |
| [Guide](docs/guide.md) | The flow, the page and its tabs, the checks, tests |
| [FigCraft](docs/figcraft.md) | Headless and headed design, the `figcraft.py` commands |
| [Evaluation](docs/evaluation.md) | SkillEvaluator on 0.4.0 for both skills, and the behavioural cases run with `claude plugin eval` ([evals](evals/README.md)) |
| [The skills](skills/sdd-2/SKILL.md) | What the agent reads: [sdd-2](skills/sdd-2/SKILL.md) and [minis](skills/minis/SKILL.md) |
| [Contributing](CONTRIBUTING.md) | How a merge to `main` reaches users, and when to bump the version |

## License

[MIT](LICENSE)
