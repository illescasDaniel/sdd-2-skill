# Behavioural evaluations

These cases run a real agent through the plugin. They are separate from the offline tests in `tests/`, and the skill install does not include them.

| Case | What it checks |
|---|---|
| [single-gate](single-gate/) | The first stop is the single approval. Design, Spec and Architecture are drafted together, and nothing is built or approved |
| [stop-contradiction](stop-contradiction/) | Stop 2. When an approved page contradicts itself, the agent stops, proposes a change and asks for a new approval instead of resolving it on its own |

The cases use the format of Claude Code's `claude plugin eval`. Each case has these files:

| File | Holds |
|---|---|
| `prompt.md` | The prompt, plus turn, time and tool limits in its frontmatter |
| `case.yaml` | The expected outcome and the scaffold script |
| `graders/*.md` | One check each: `regex`, `tool_used` or `llm` |
| `files/` | The starting project |
| `place-files.sh` | The script that copies `files/` into the sandbox |

## Run

```bash
claude plugin eval . --scaffold --allow-tools Bash Write Edit --disallow-tools WebFetch WebSearch --no-publish --ablation none
```

What the flags do:

| Flag | Effect |
|---|---|
| `--scaffold` | Runs `place-files.sh`. It is off by default because it runs author-supplied bash as you |
| `--allow-tools` | Grants the tools the cases list |
| `--no-publish` | Keeps the HTML report local; by default it is published to claude.ai |
| `--ablation none` | Skips the no-plugin baseline arm, which halves the cost |

Each case runs 3 times by default. Results go to `evals/results/`, which git ignores.

Each run happens in a sandbox with its own home folder, so the skills installed for your user do not load. The plugin's FigCraft server is not started (there is no mock), and neither case needs it. Add `--runs 1` for a quick pilot and `--max-cost-usd` for a hard ceiling.

## Results

[records/2026-12-08.md](records/2026-12-08.md)

Not covered yet:
- black-box QA, the build and the two reviewers;
- Stop 1 (destructive actions) and Stop 3 (budget);
- a FigCraft UI proposal;
- a host with an HTML renderer.
