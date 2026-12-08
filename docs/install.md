# Install

## As a Claude Code plugin (recommended)

The plugin bundles the skill and registers FigCraft's headless MCP server. It ships no binary, so install [FigCraft](https://github.com/storytold/figcraft) yourself first. The plugin finds it in either of these places:
- the Linux AppImage in `~/Applications`, `~/.local/bin`, `/opt` or `/usr/local/bin`;
- `figcraft-cli` on `PATH`.

In Claude Code:

```
/plugin marketplace add illescasDaniel/claude-plugins
/plugin install sdd-2@illescasdaniel
```

The same from a shell:

```bash
claude plugin marketplace add illescasDaniel/claude-plugins
```

```bash
claude plugin install sdd-2@illescasdaniel
```

`illescasDaniel/claude-plugins` is the author's marketplace, a list of plugins. This repository is also a marketplace on its own (`claude plugin marketplace add illescasDaniel/sdd-2-skill`, then `sdd-2@sdd-2`), which is handy for trying a local checkout: pass its path instead of the GitHub name.

- **Skill names:** plugin skills are namespaced: `sdd-2:sdd-2` for features and `sdd-2:minis` for small changes. Asking for "sdd-2" or "sdd-2 mini" is enough.
- **FigCraft somewhere else:** set the plugin option **FigCraft CLI** (`/plugin configure sdd-2@illescasdaniel`) to the path of `figcraft-cli` or the AppImage. Leave it empty to use the search above.
- **The MCP server:** `figcraft.py serve` starts FigCraft headless, with file access confined to the project's `sdd/` folder. `claude mcp list` shows it as `plugin:sdd-2:figcraft`.
- **Projects without `sdd/`:** until the folder exists, the server writes only to a scratch folder under the plugin's data folder, and says so. Create `sdd/` and reconnect with `/mcp` before saving a design.

### Updating

```
/plugin marketplace update illescasdaniel
```

This refreshes the marketplace and updates sdd-2 when its version went up; it then says "1 plugin bumped". Run `/reload-plugins` or restart the session. If the plugin was not updated, run `claude plugin update sdd-2@illescasdaniel` in a shell, then restart. Inside Claude Code, `/plugin update ...` opens the plugin browser instead of updating. An update arrives when the plugin's version number goes up ([CONTRIBUTING.md](../CONTRIBUTING.md)).

## As a plain skill (any agent)

Copy the skill folders into your agent's skills directory, for example for Claude Code:

```bash
cp -r skills/sdd-2 skills/minis ~/.claude/skills/
```

`minis` runs the scripts in `sdd-2`, so keep the two folders side by side.

The skill then drives FigCraft through `figcraft.py call`, with nothing to register. `figcraft.py mcp-config --root sdd` prints the command that registers the headless server with Claude Code or Codex if you want the tools in the agent directly.

## Requirements

- Python 3 (standard library only) for the scripts.
- FigCraft 0.20.0 or later for UI features. Only the Linux AppImage has been tried; on macOS and Windows, set `FIGCRAFT_CLI`. Without FigCraft the agent says so at the start, and a UI proposal then needs your explicit waiver.
- Mermaid CLI (`mmdc`), only for `mermaid_check.py`, which parses the diagrams.
- A host that can spawn fresh subagents for the two reviewers (one checker in mini). Otherwise their checks are labelled "not independent".

## Limits

- The unattended phase, black-box QA and the read-only review are enforced by instructions, not technically.
- FigCraft is alpha software. The exported PNGs and their hashes are the durable record of an approved design.
- The chat view is capped at 12 KB, so Mermaid shows as source there. GitHub and IDE previews draw it.
