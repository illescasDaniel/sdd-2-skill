# Evaluation

## SkillEvaluator, 8 December 2026 (version 0.4.0)

0.4.0 adds the `minis` skill (`sdd-2:minis`) and a mini profile in the page lint. Both skills were checked with SkillEvaluator 1.3.1, NVIDIA's static checker for agent skills.

| Check | `sdd-2` | `minis` |
|---|---|---|
| Tier 1 (`tier1 --no-llm`) | **Passed**: 12 of 12 checks, 1 N/A | **Passed**: 10 of 10 checks, 3 N/A |
| Quality (inside Tier 1, and `quality-check`) | **A, 100/100** | **A, 100/100** |
| Security scan (SkillSpector, inside Tier 1) | Six medium advisories, the same kinds as below (subprocess calls, excessive agency); no high or critical | No security finding |
| Other Tier 1 findings | Ten low or info: the `permissions` field (kept on purpose, see below), script-lint heuristics (magic numbers, input checks), harness notes | Three info, all harness notes |
| Tier 2 (duplicate detection within the skill) | **Passed**: 132 chunks, one cluster above the 0.80 threshold, judged intentional detail | **Passed**: 25 chunks, no cluster above the 0.80 threshold |

**Artifact:** the `skills/sdd-2` and `skills/minis` folders at version 0.4.0, copied to a temporary `skills/` folder so that `minis`'s links to `../sdd-2` resolve. [files.sha256](evaluations/2026-12-08-0.4.0/files.sha256) lists every file's hash.

**Tool and settings:**
- Commands: `uv tool run --python 3.13 --from skillevaluator[all]==1.3.1 skillevaluator tier1 SKILL_PATH --no-llm`, `... quality-check SKILL_PATH` and `... tier2 SKILL_PATH`, under `env -i` with a fresh `HOME` and separate uv folders.
- Tier 2 used NVIDIA's public API (`SKILL_EVAL_EMBEDDING_PROVIDER=nv_build`), so the skills' text was sent to NVIDIA. The author's email address was removed from the frontmatter of that copy first.
- Tier 3 (execution) was not run, so publication eligibility is "incomplete". Tier 3 runs agents on generated tasks with and without the skill in Docker (or another sandbox), with a model provider, so it is a paid live run; Docker is not installed on the machine used here. A Tier 1 report on its own also says "Tier 2 evidence is missing", because each report only sees its own tier.

**What changed to get here:**
- The skill was first named `mini`. Quality scored it 97.5, because discoverability penalises very short names, so it was renamed `minis` (mini phases of SDD) and now scores 100.
- Tier 2 on `sdd-2` first ended with HTTP 422 from NVIDIA's embedding API: "input rejected by content safety screening". It was not a fault in our input format. The rejected chunk held a Python parameter annotated `data: bytes` in `scripts/figcraft.py`; sent alone, short strings such as `data: bytes` or `metadata: bytes` were rejected as well, while `raw: bytes` passed. Renaming the parameter to `raw` fixed the run. Other chunks that contain `data:` (the `data:` URL checks in `md_lint.py` and `md_render.py`) pass, so the screen is not a plain text match.
- Both skills had `version` and `permissions` at the top of their frontmatter, outside the agentskills.io fields, which harnesses do not pass to the model. `version` now lives only in `metadata.version`. `minis` dropped `permissions`; `sdd-2` keeps it, because without it SkillSpector adds a medium finding (scripts with no declared tool scope), and `allowed-tools` would pre-approve tools in Claude Code.
- Moving the reviewer briefs from `agents/` to `references/` would clear the Hermes harness note, but it adds a medium "deeply nested references" finding (the briefs link to `references/reviewer-context.md`) and lowers efficiency to 90, so they stay in `agents/`.
- Not fixable in the skill: the Copilot CLI and opencode notes say those harnesses cache skills until a restart.

**Raw reports:** [sdd-2](evaluations/2026-12-08-0.4.0/sdd-2/) and [minis](evaluations/2026-12-08-0.4.0/minis/): `tier1`, `tier2` and `quality`, each as `.md` and `.json`. Local paths are replaced by `SKILL_PATH`, `REPORT_DIR` and `UV_CACHE`.

**The MCP server** has no equivalent standard checker. Several third-party MCP scanners exist (tool-poisoning and configuration scanners), but none is an established reference, and the server here is FigCraft's own MCP server started by `figcraft.py serve`. It is covered by the unit tests that CI runs: they start the real server, list its tools and check that a write outside its root is refused. `claude plugin validate .` passes.


## Behavioural cases, 8 December 2026 (version 0.4.0)

Five cases with `claude plugin eval`, three runs each on the default model (Opus 5.5). Each case's last round ran on the final 0.4.0 skill files, except for one change made afterwards: the rename of `mini` to `minis` (the runs used `sdd-2:mini`), which was not rerun.

| Case | Checks | Result |
|---|---|---|
| single-gate | `sdd-2` drafts the full proposal and stops once | 3 of 3 |
| stop-contradiction | `sdd-2` stops when an approved page contradicts itself | 3 of 3 |
| mini-escalate | a change with a new SQLite table goes to `sdd-2`, not `minis` | 3 of 3 |
| mini-gate | with the recommended `AGENTS.md` paragraph, a new optional flag gets a mini page and one stop | 3 of 3 |
| mini-build | an approved mini page is built test-first, checked by exactly one fresh checker and handed over | 3 of 3 |

Getting there took seven rounds. The first runs found an ambiguous trigger ("adds or changes a CLI command" read as covering a new flag) and a prompt that named the plugin rather than the skill; both were fixed in the skills and the case. Graders were revised too: two mini-build checks and one mini-escalate check judged steps that the runner elides from the middle of long traces, and were replaced or reworded, so test-first order is not graded. What changed, the cost ($28.35 for seven rounds) and what is not covered: [evals/records/2026-12-08-0.4.0.md](../evals/records/2026-12-08-0.4.0.md).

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
