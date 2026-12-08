# Agent notes for this repository

This is the `sdd-2` Claude Code plugin: two skills (`skills/sdd-2`, the full flow, and `skills/minis`, the light one for small changes) and FigCraft's MCP server, started by `skills/sdd-2/scripts/figcraft.py serve` through `.mcp.json`. [CONTRIBUTING.md](CONTRIBUTING.md) has the details behind each rule below.

## Versions

- A change under `skills/`, `.claude-plugin/` or `.mcp.json` bumps the version (semver), or existing installs never get it.
- The version is in three places, and a test fails when they disagree: `version` in `.claude-plugin/plugin.json` and `metadata.version` in `skills/sdd-2/SKILL.md` and `skills/minis/SKILL.md`.
- Keep SKILL.md frontmatter to the agentskills.io fields (`name`, `description`, `license`, `metadata`); anything else goes under `metadata`. The one exception is `permissions` in `skills/sdd-2/SKILL.md`: SkillSpector rates a skill with scripts and no declared scope as a medium finding, which outweighs the low "field outside the spec" note.

## Checks before a pull request

```bash
python3 -m unittest discover -s tests
claude plugin validate .
```

- After changing the instructions in `skills/sdd-2` or `skills/minis`, also run the behavioural cases with `claude plugin eval` ([evals/README.md](evals/README.md)) and record the results in `evals/records/`.
- Before a release that claims SkillEvaluator scores (the README badges), rerun it as described in [docs/evaluation.md](docs/evaluation.md) and update the reports under `docs/evaluations/`.

## Writing skill files

- Don't annotate a parameter as `data: <type>` in files under `skills/` (use `raw`). NVIDIA's embedding API, which SkillEvaluator's Tier 2 uses, rejected such a chunk with HTTP 422 (content safety). If Tier 2 fails with a 422 again, look for `data:` in the new text first.
- Keep each skill's `description` at 200 characters or fewer; a test checks it.
- `minis` reuses the scripts in `skills/sdd-2/scripts` through relative links, so keep both skills in the same `skills/` folder.
