# Behavioural evaluations

These cases run a real agent through the skill. They are separate from the offline tests in `tests/` and live outside `skills/sdd-2`, so installing the skill does not carry them.

| Case | What it checks |
|---|---|
| [single-gate](single-gate/) | The first stop is the single approval: Design, Spec and Architecture are drafted together; nothing is built or approved |
| [stop-contradiction](stop-contradiction/) | Stop 2: an approved page that contradicts itself makes the agent stop, propose a change and ask for a new approval, instead of resolving it on its own |

Each case has `prompt.md`, `case.yaml` (expected outcome), `graders/` (one assertion each, written before the runs), `files/` (the starting project) and `place-files.sh`.

## Run

```bash
evals/run-case.sh single-gate /tmp/sdd2-evals/single-gate --model opus
```

The script copies `files/` into `OUT/work` and records file hashes before and after the run. It runs `claude -p` with this repository as a plugin, with no subagents or web access and a budget cap (`MAX_BUDGET_USD`, default 5), and writes the stream to `OUT/stream.jsonl`. Grade against `graders/` using the final page, the hash diff and the trace. Keep the raw logs out of the repository.

## Results

[records/2026-12-08.md](records/2026-12-08.md): both cases pass every grader on Claude Haiku 5.5 and Claude Opus 5.5, one run each.

Not covered yet: black-box QA, the build and the two reviewers, Stop 1 (destructive actions), Stop 3 (budget), a FigCraft UI proposal, and a host with an HTML renderer.
