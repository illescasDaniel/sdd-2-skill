# Designing UI in FigCraft

For a UI change, the design file is the design. The user reviews it as the finished product: it must look and read exactly as they expect the final result to. The page lists its frames and, at approval, holds PNG exports of them.

The default tool is [FigCraft](https://github.com/storytold/figcraft), an open-source native design app (frames, auto layout, components, prototypes) with a headless CLI and an MCP server. It needs no account and no Figma: the design is a local `.figcraft` file that lives next to the page and can be committed. The steps below were run against FigCraft 0.20.0 (Linux AppImage) on 8 December 2026; where FigCraft behaves differently in a later version, the tool wins: fix this file.

## What the design must contain

- **Every screen the feature adds or changes, in every state it touches:** default, empty, loading, error (one per failure ID that reaches the screen), success, disabled, and any other state the behaviour creates. A state that is not designed is not decided, and the build would have to guess it.
- **Real copy and real data shapes:** actual labels, messages and numbers from the walkthrough, not lorem ipsum or "Button".
- **Viewports that matter:** the widths the product supports, at least one narrow one (320 px for web) when the screen is responsive. Light and dark if the product has both.
- **Flows:** the transitions between frames (a prototype interaction with its trigger), so navigation and the order of states are decided too.
- **The project's design system:** reuse its components, tokens and spacing where it has them; a new component is named as new in the page. Repeated UI (buttons, rows, inputs) is a component with instances, not copied layers.
- **Fidelity:** exactly what should be built, down to alignment and states. If something is only a sketch, say so in the frame name (`SKETCH`) and do not count it as designed.

## Files and naming

- One design file per feature: `sdd/design/<feature>.figcraft`, with one page named after the feature (`csv-export`).
- Top-level frames named `Screen / state`, with the viewport added when there are several (`Report / too many rows / 320`). Names are unique and must give unique file names once lowercased with every run of other characters turned into `-` (`report-too-many-rows-320.png`), because the page, the scenarios, the exports and the QA tester refer to them by name.
- Order frames left to right along the main flow, failure states after the state they come from.
- Annotate every top-level frame with its scenario and failure IDs (`S2, F1`): `annotation.add {id: <numeric node id>, label: "S2, F1"}`. Pass the numeric ID: in 0.20.0 a name in `id` is not looked up and the note lands on the current selection instead. `figcraft.py check` compares these labels with the page's frame table.

## Setup and the agent's check at the start

```bash
python3 <skill-dir>/scripts/figcraft.py locate          # which FigCraft CLI is used, and its version; exit 3 when none
```

`locate` uses `$FIGCRAFT_CLI` (a `figcraft-cli` binary or the FigCraft AppImage, which runs its bundled CLI as `<AppImage> cli ...`), then `figcraft-cli` on `PATH`, then a `FigCraft*.AppImage` in `~/Applications`, `~/.local/bin`, `/opt` or `/usr/local/bin`. On macOS and Windows set `FIGCRAFT_CLI` to the installed `figcraft-cli`; those platforms were not tried. Install from the project's releases (AppImage, Debian, RPM, Flatpak, macOS, Windows) or `brew install --cask figcraft`. If no CLI is found, tell the user at the start and ask whether they will install it, use another tool, or proceed without a visual design; a UI proposal without one reaches approval only if the user waives it, which is recorded in Approvals. Describing the screens in text is not a design.

### Headless (the default)

FigCraft's MCP server runs without a window when started with `--headless`. It then needs both `--automation-read-root` and `--automation-write-root` (existing folders) and refuses any read or write outside them. Confine it to the project's `sdd/` folder. Three ways to use it:

- **From the sdd-2 Claude Code plugin:** the plugin starts the server itself (`figcraft.py serve`), confined to `<project>/sdd`; its tools appear as `mcp__plugin_sdd-2_figcraft__*`. If `sdd/` did not exist when the session started, the server may read the project but writes only to a scratch folder: create `sdd/design/`, then reconnect the server with `/mcp`, or use `figcraft.py call` for this session.

- **Through the shell, nothing to register:** `figcraft.py call STEPS.json --root sdd` starts one headless session, runs the MCP tool calls in `STEPS.json` (a JSON array of `{"tool": ..., "args": {...}, "save": "shot.png"}`) in order, prints one JSON line per step and saves screenshots. Start each session with `open_file` on the design file and end it with `save_file`; paths in the steps are relative to the folder you run it from. Nodes created in a new document get the same IDs every run, so a later step can name them. `examples/csv-export/design-steps.json` in the skill's repository builds the worked example this way.
- **As an MCP server in the agent host:** `figcraft.py mcp-config --root sdd [--host claude|codex|json]` prints the command that registers it (for Claude Code: `claude mcp add figcraft -- <cli> mcp --headless --no-system-fonts --automation-read-root <sdd> --automation-write-root <sdd>`). It only prints; adding a server changes the user's configuration, so ask first. The host usually needs a restart to see the new tools.

### Headed (when the user wants to watch or comment live)

The user starts the app with a local control port and the same roots, opening the design file:

```bash
figcraft --control 47800 --automation-read-root sdd --automation-write-root sdd sdd/design/<feature>.figcraft
```

(with the AppImage: `<FigCraft.AppImage> --control 47800 ...`). The agent then drives that window with `figcraft.py call STEPS.json --attach 47800`, or registers `figcraft-cli mcp --attach 47800`. Every edit appears on the user's canvas, and comments the user adds can be read with `comment.list` or waited for with `wait_for_changes`. In 0.20.0 `--attach` prints a deprecation notice: FigCraft's replacement is a switch in the ArtCraft Launcher that lets agents use the open window, which was not tried here. A `screenshot` with `window: true` needs the window visible on screen; a plain `screenshot` renders the page either way.

## The tools the procedure uses

| Need | FigCraft (MCP tool or engine command) |
|---|---|
| Create frames and their contents in one call | `create_node` with `children` and `props` (fill, layout, gap, padding, sizing, font) |
| Reuse a component | `component.create`, `instance.create`, `component.combineVariants` |
| Look at the result | `screenshot` (PNG of the page or of given layers) |
| Read node IDs and structure | `inspect_document`, `get_node`; or `figcraft-cli info --json FILE` |
| Scenario IDs on frames | `annotation.add`, `annotation.list` |
| Flows | `proto.interaction.add {id, trigger: {type: onClick}, action: {type: navigate, dest: <frame id>}}`, `proto.flow.add {start, name}` |
| Design review before the user sees it | `design.audit` (spacing, radii, type, colour, contrast, copy, naming), `design.fix` for the fixable findings; `figcraft.py audit FILE` |
| Save | `save_file {path}` (the folder must exist: create `sdd/design/` first) |
| Export the approved frames | `figcraft.py export FILE --out DIR` (one PNG per top-level frame, built-in fonts only, plus `manifest.json`) |
| Compare a capture of the build with a frame | `compare_design {id, image}`; `figcraft.py compare FILE --frame NAME --image PNG` |

Run `list_commands {filter}` for anything else: every menu item is a command.

## Agent procedure

1. **Check access** with `figcraft.py locate` and say what you found (step above).
2. **Build the frames** in `sdd/design/<feature>.figcraft` from the walkthrough: the page, the frames, the components, the flow links and the annotations. Take a `screenshot` after each screen and look at it before moving on.
3. **Review the design yourself:** `figcraft.py audit sdd/design/<feature>.figcraft` (exit 1 on a high finding; `--fail-on medium` is stricter). Apply `design.fix` for fixable findings and fix the rest by hand, or record why a finding stays.
4. **Mirror into the page.** Fill the Design report's frame table (Frame, Node, Viewport, Scenario) with the node IDs from `figcraft-cli info` and the `**Design file:**` line with the path relative to the page, in backticks: `design/<feature>.figcraft`. Add or update the scenarios for every new frame and state, then run `figcraft.py check sdd/<feature>.md`.
5. **Present.** In chat, name the file and the frames that are new or changed this round, and render the `proposal` view. The user opens the file in FigCraft (`figcraft sdd/design/<feature>.figcraft`); say which frames to look at first. To show a frame in chat, export it to a scratch folder and display the PNG if the host can show images.
6. **Iterate.** Apply feedback in the design file first, then update the three tabs in the same turn, run `audit` and `check`, and render again, naming the frames that changed. Comments the user left in the file are listed by `comment.list`.
7. **Snapshot at approval.** `figcraft.py export sdd/design/<feature>.figcraft --out sdd/assets/<feature>/design`, embed each PNG in the Design report with `![Report / too many rows](assets/<feature>/design/report-too-many-rows.png)`, and put the first 12 characters of `design_sha256` from `manifest.json` on the `**Design file:**` line. That hash is the approved version: in 0.20.0 a headless save writes no version history (`version.list` stays empty), so FigCraft's own versions cannot identify it. From then on the exports are what the QA tester and the code reviewer compare against; the QA tester also gets the design file path, to measure its captures with `figcraft.py compare`.
8. **During the build** do not edit the design file. `figcraft.py check` fails when the file's hash no longer matches the approved export; a design change found necessary is a stop (`references/workflow.md`, Stops) and reopens the proposal.

## Other design tools

Any tool that lets an agent create frames and export them (Penpot, the official Figma MCP server and similar) fits the same procedure: only step 1, the audit and the export call change, and `figcraft.py` does not apply. Keep the same page contract: a `**Design file:**` line, a frame table with a Scenario column, exports under `sdd/assets/<feature>/design/`, and the version identifier recorded at approval.
