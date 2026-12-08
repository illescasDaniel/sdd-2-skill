# Evaluation

## SkillEvaluator, 8 December 2026 (version 0.4.0)

| Check | Result |
|---|---|
| Tier 1 (`tier1 --no-llm`) | **Passed**: 12 of 12 validators, 1 N/A (no dependency files) |
| Quality (`quality-check`) | **A, 100/100** (correctness, discoverability, reliability, efficiency) |
| Security scan (SkillSpector 2.13.7) | Passed; risk score 35/100, six medium advisories, no high or critical findings |

**Artifact:** the `skills/sdd-2` folder as it is in this repository at the time of writing (not yet committed); [files.sha256](evaluations/2026-12-08/files.sha256) lists every file's hash. It was copied to a temporary directory named `sdd-2` before the run.

**Tool and settings:** `uv tool run --python 3.13 --from skillevaluator[all]==1.3.1 skillevaluator tier1 SKILL_PATH --no-llm` and `... quality-check SKILL_PATH`, under `env -i` with a fresh `HOME` and separate uv tool and cache folders. No LLM was used. Tier 2 (duplicate detection, which sends the skill to NVIDIA's embedding API) and Tier 3 (execution) were not run, so publication eligibility is "incomplete".

**Raw reports:** [tier1.md](evaluations/2026-12-08/tier1.md), [tier1.json](evaluations/2026-12-08/tier1.json), [quality.md](evaluations/2026-12-08/quality.md), [quality.json](evaluations/2026-12-08/quality.json). Local paths in them are replaced by `SKILL_PATH`, `REPORT_DIR` and `UV_CACHE`.

### Security advisories (medium, accepted)

- **Dangerous code execution / data flow (AST4, TT2):** `scripts/figcraft.py` starts `figcraft-cli` and `scripts/mermaid_check.py` starts `mmdc` through `subprocess`. Both use fixed argument lists without a shell and a timeout; headless FigCraft is confined to the folder given as its root. See Limitations in `SKILL.md`.
- **Excessive agency (EA2):** flagged on the instruction list in `SKILL.md` and on the code reviewer's fix guidance. The unattended build is the skill's purpose; it is bounded by the stops in `references/workflow.md` (destructive or out-of-sandbox actions, a wrong proposal, a spent budget) and the spec's autonomy boundary.

### What changed to get here

The first run on this version failed Tier 1. The fixes:

- A dead link: the template linked to `design/csv-export.figcraft`, which does not exist next to the template. The path is now plain code text.
- SkillSpector could not fully analyse `scripts/md_view.py` ("obfuscated instruction text", reported as high). The cause was not a single line: the scanner flagged the combination of the lint functions with the parsing helpers. The lint moved into its own module, `scripts/md_lint.py`, with no change in behaviour (the 70 tests pass unchanged).
- A "network" capability on `scripts/figcraft.py`, triggered by a docstring that called the class an MCP client of a server. Reworded; the script makes no network connections.
- An "anti-refusal" pattern on the QA tester's "you do not judge code quality". Reworded.
- A whitespace-padding pattern from a deeply indented continuation line, a reference SkillSpector took for a missing file (`` `subprocess.run` `` in backticks), and a description over 200 characters. Fixed.

### Limits

These are static checks of the skill folder. They do not show whether an agent follows the single-approval flow, stops where it should, or keeps QA black-box; no behavioural evaluation of this version has been run. The score is the skill's, not the score of any project built with it.

## Earlier results

The source skill (`sdd-html-feature-beta-md` 0.2.0, in [sdd-html-feature-skill](https://github.com/illescasDaniel/sdd-html-feature-skill)) scored A, 100/100 with SkillEvaluator 1.3.1 on 4 December 2026. That result belongs to a different, three-gate version and does not carry over.
