<p align="center"><img src="assets/icon.svg" alt="sdd-2 icon: a spec page with a check mark" width="96"></p>

<h1 align="center">sdd-2</h1>

<p align="center"><b>Approve once. Then let the agent build.</b><br>Spec-driven development for coding agents, with designs drawn in FigCraft.</p>

<p align="center"><a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3a3a3a"></a> <a href="docs/install.md"><img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757"></a> <a href="docs/evaluation.md"><img alt="SkillEvaluator 1.3.1: quality A, 100/100 and Tier 2 passed on 0.1.0; Tier 1 passed on 0.2.0" src="https://img.shields.io/badge/SkillEvaluator-A%20100%2F100-2e7d32"></a></p>

First the agent writes the whole proposal: the **design** (UI frames in [FigCraft](https://github.com/storytold/figcraft), Mermaid for systems), the **spec** and the **architecture**, kept in step. You refine it until nothing is open, then approve it **once**. From there the agent works on its own: tests first, then code. Next comes a black-box QA pass and a code review by two fresh subagents, then one round of fixes and a report. It all lives in one Markdown page per feature, `sdd/<feature>.md`.

<img src="assets/workflow.svg" alt="Workflow: a proposal of design, spec and architecture; one approval, with changes looping back; then unattended: tests first and code, black-box QA and a code and spec review in parallel, one fix round, handoff. The agent stops only for destructive actions, a wrong proposal or a spent budget." width="100%">

## Install

In Claude Code, with [FigCraft](https://github.com/storytold/figcraft) installed:

```
/plugin marketplace add illescasDaniel/claude-plugins
/plugin install sdd-2@illescasdaniel
```

Then ask: *"use sdd-2 to add CSV export to the report page"*. Reply **approved** when the proposal is right.

To update to a new version:

```
/plugin marketplace update illescasdaniel
```

It reports "1 plugin bumped" when it updated sdd-2; run `/reload-plugins` or restart the session. If it doesn't update it, run `claude plugin update sdd-2@illescasdaniel` in a shell.

The plugin includes the skill and FigCraft's headless MCP server. To use it as a plain skill with any agent, copy `skills/sdd-2` into your skills folder. More options and requirements: [docs/install.md](docs/install.md).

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
| [Evaluation](docs/evaluation.md) | SkillEvaluator: Tier 1 passed on 0.2.0; Tier 2 and quality A 100/100 measured on 0.1.0. Behavioural cases: 14 of 14 runs with the plugin passed, incl. `claude plugin eval` ([evals](evals/README.md)) |
| [The skill](skills/sdd-2/SKILL.md) | What the agent reads |
| [Contributing](CONTRIBUTING.md) | How a merge to `main` reaches users, and when to bump the version |

## License

[MIT](LICENSE)
