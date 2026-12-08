# Contributing

## How a change reaches users

`main` is the release branch. The plugin is installed from the [illescasdaniel marketplace](https://github.com/illescasDaniel/claude-plugins), which points at this repository's default branch, so a merge into `main` is a release:

- **New installs** (`/plugin install sdd-2@illescasdaniel`) get `main` as it is, right away.
- **Existing installs** get the change only when the version number goes up. Claude Code keeps one copy per version, and with an unchanged version `claude plugin update` reports "already at the latest version", even after the user runs `/plugin marketplace update illescasdaniel`. This was checked with Claude Code's plugin commands on 8 December 2026.

So a pull request that changes what users get (anything under `skills/`, `.claude-plugin/` or `.mcp.json`) also bumps the version, using [semantic versioning](https://semver.org): patch for fixes, minor for new behaviour, major for changes to the page format or the flow. The version lives in three places, and a test fails when they disagree:

- `.claude-plugin/plugin.json`: `version`
- `skills/sdd-2/SKILL.md`: `metadata.version`
- `skills/minis/SKILL.md`: `metadata.version`

Changes that users do not get through the plugin (docs, tests, evals, examples) need no bump.

Users then update with:

```
/plugin marketplace update illescasdaniel
```

which updates the plugin too ("1 plugin bumped"), then `/reload-plugins` or a restart. `claude plugin update sdd-2@illescasdaniel` in a shell is the fallback.

CI tags each new version on `main` as `sdd-2--v<version>` (the format of `claude plugin tag .`) once the tests pass, so bumping the version is all a release needs.

## Before opening a pull request

```bash
python3 -m unittest discover -s tests
```

```bash
claude plugin validate .
```

If you change the instructions in `skills/sdd-2` or `skills/minis`, run the behavioural cases with `claude plugin eval` ([evals/](evals/README.md)) as well, and rerun SkillEvaluator ([docs/evaluation.md](docs/evaluation.md)) before a release that claims its scores.

Don't annotate a parameter as `data: <type>` under `skills/` (use `raw`): NVIDIA's embedding API, which SkillEvaluator's Tier 2 uses, rejected such a chunk with HTTP 422 (content safety). See [docs/evaluation.md](docs/evaluation.md).
