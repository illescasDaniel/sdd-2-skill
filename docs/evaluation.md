# Evaluation

## Tier 1 recheck, 8 December 2026 (version 0.2.0)

0.2.0 adds design proposals and merges (`figcraft.py propose` and `merge`). Only Tier 1 was rerun on it, offline (`tier1 SKILL_PATH --no-llm`, SkillEvaluator 1.3.1, on a copy of the files git tracks): **passed**, every validator, quality A, six medium security advisories of the kinds listed below (excessive agency, subprocess calls) and no high or critical finding. Tier 2 and the full quality check below were not rerun, so their results describe 0.1.0.

## SkillEvaluator, 8 December 2026 (version 0.1.0)

| Check | Result |
|---|---|
| Tier 1 (`tier1 --no-llm`) | **Passed**: 12 of 12 validators, 1 N/A (no dependency files) |
| Tier 2 (`tier2`, duplicate detection within the skill) | **Passed**: 109 chunks, one cluster above the 0.80 threshold, judged intentional detail in 3 of 3 runs |
| Quality (`quality-check`) | **A, 100/100** (correctness, discoverability, reliability, efficiency) |
| Security scan (SkillSpector, inside Tier 1) | Passed: risk score 35/100, seven medium advisories, no high or critical findings |

**Artifact:** the `skills/sdd-2` folder at version 0.1.0, as committed with this file. [files.sha256](evaluations/2026-12-08/files.sha256) lists every file's hash. The folder was copied to a temporary directory named `sdd-2` before the run.

**Tool and settings:**
- Commands: `uv tool run --python 3.13 --from skillevaluator[all]==1.3.1 skillevaluator tier1 SKILL_PATH --no-llm`, then `... tier2 SKILL_PATH` and `... quality-check SKILL_PATH`.
- Environment: run under `env -i` with a fresh `HOME` and separate uv tool and cache folders.
- Tier 2 used NVIDIA's public API (`SKILL_EVAL_EMBEDDING_PROVIDER=nv_build`) for the embeddings and for the LLM verdict on each cluster, so the skill's text was sent to NVIDIA. That includes the author name and address in the frontmatter.
- Tier 2 compared the skill with itself only: no catalog of other skills was supplied.
- Tier 3 (execution) was not run, so publication eligibility is "incomplete".

**Raw reports:** [tier1.md](evaluations/2026-12-08/tier1.md), [tier1.json](evaluations/2026-12-08/tier1.json), [tier2.md](evaluations/2026-12-08/tier2.md), [tier2.json](evaluations/2026-12-08/tier2.json), [quality.md](evaluations/2026-12-08/quality.md), [quality.json](evaluations/2026-12-08/quality.json). Local paths in them are replaced by `SKILL_PATH`, `REPORT_DIR` and `UV_CACHE`.

### Security advisories (medium, accepted)

- **Dangerous code execution / data flow (AST4, TT2):**
  - `scripts/figcraft.py` starts `figcraft-cli`, and `scripts/mermaid_check.py` starts `mmdc`. Both go through `subprocess`, with fixed argument lists, no shell and a timeout.
  - `figcraft.py serve`, the plugin's MCP server, runs FigCraft as a child process that shares its input and output.
  - Headless FigCraft is confined to the folders given as its roots.
  - See Limitations in `SKILL.md`.
- **Excessive agency (EA2):**
  - Flagged on the instruction list in `SKILL.md` and on the code reviewer's fix guidance.
  - The unattended build is the skill's purpose. It is bounded by the stops in `references/workflow.md` (destructive or out-of-sandbox actions, a wrong proposal, a spent budget) and by the spec's autonomy boundary.

### What changed to get here

- **The first Tier 1 run on the plugin version failed.** `figcraft.py serve` handed its process over to FigCraft with `os.execv`, which SkillSpector rates high risk. It now starts FigCraft with `subprocess.run` and returns its exit code. A test runs the real server and checks that it answers `tools/list` and refuses a write outside the root.
- **One of three Tier 2 runs on that version failed.** It judged the template's Walkthrough paragraph a duplicate of its Scenarios. The other two runs judged the same pair intentional, so the verdict is not deterministic. The Walkthrough now describes the states each path reaches (focus, announcements, the 320 px layout) and leaves the inputs and outputs to the Spec. In three further runs that pair no longer formed a cluster.
- **Pre-release drafts of the same skill (numbered 0.4.0 and 0.5.0 before the numbering restarted at 0.1.0) needed these fixes to pass Tier 1:**
  - a dead link in the template;
  - the lint moved out of `md_view.py` into `md_lint.py`, after SkillSpector could not analyse the combined file;
  - a docstring read as a network capability;
  - an "anti-refusal" phrase;
  - a whitespace-padding pattern;
  - a backticked name taken for a missing file;
  - a description over 200 characters.

### Limits

These are static checks of the skill folder. The score is the skill's, not the score of any project built with it.

## Behavioural cases, 8 December 2026

Two cases: single-gate and stop-contradiction.
- **Claude Code's `claude plugin eval`:** in a sandbox on the default model (Opus 5.5), every check passed in 3 of 3 runs per case.
- **Hand-run:** one run per case on Haiku 5.5 and on Opus 5.5, and every check passed in all four.

In both, the agent drafted the full proposal and stopped once for approval. When the approved page contradicted itself, it stopped and asked.

A baseline run without the plugin also stopped on the contradiction, because the page's own autonomy boundary tells it to. Setup, grades and limits: [evals/records/2026-12-08.md](../evals/records/2026-12-08.md). Not covered yet: black-box QA, the build and review phase, Stops 1 and 3, and FigCraft UI proposals.

## Earlier results

The source skill (`sdd-html-feature-beta-md` 0.2.0, in [sdd-html-feature-skill](https://github.com/illescasDaniel/sdd-html-feature-skill)) scored A, 100/100 with SkillEvaluator 1.3.1 on 4 December 2026. That result belongs to a different version with three approval gates and does not carry over.
