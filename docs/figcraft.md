# Designing in FigCraft

[FigCraft](https://github.com/storytold/figcraft) is an open-source native design app with a CLI and an MCP server. The skill drives it **headless** by default: no window, and file access confined to the project's `sdd/` folder.

## Main design and proposals

- **`sdd/design.figcraft`** is the main design: the app as it is built today.
- **`sdd/design/<feature>.figcraft`** is one feature's proposal: a copy of the main design with a FigCraft branch named after the feature. The agent edits only the branch, so the proposal holds this feature's changes and nothing else. The page lists only the frames it adds or changes, and only those are exported at approval.
- **Merge.** After you accept the handoff, `figcraft.py merge` merges the branch into the main design with FigCraft's three-way merge, keeping what other features merged in the meantime. When both changed the same layer, it stops and the agent asks you which side wins.
- **No main design yet:** the first proposal starts from an empty file, and its merge creates `sdd/design.figcraft`.
- **Parallel features** each have their own proposal and merge in any order.

FigCraft's branch format is undocumented, and `figcraft.py` reads and writes it directly. This was tried with FigCraft 0.20.0 only.

## Commands

```bash
python3 skills/sdd-2/scripts/figcraft.py locate                                    # finds figcraft-cli or the AppImage
python3 skills/sdd-2/scripts/figcraft.py propose <feature>                         # sdd/design/<feature>.figcraft, a branch of sdd/design.figcraft
python3 skills/sdd-2/scripts/figcraft.py call steps.json --root sdd --branch sdd/design/<feature>.figcraft   # MCP tool calls on the branch
python3 skills/sdd-2/scripts/figcraft.py audit sdd/design/<feature>.figcraft       # FigCraft's design review
python3 skills/sdd-2/scripts/figcraft.py export sdd/design/<feature>.figcraft --out sdd/assets/<feature>/design   # added or changed frames
python3 skills/sdd-2/scripts/figcraft.py check sdd/<feature>.md                    # page frame table vs design file and exports
python3 skills/sdd-2/scripts/figcraft.py compare sdd/design/<feature>.figcraft --frame NAME --image capture.png
python3 skills/sdd-2/scripts/figcraft.py merge sdd/design/<feature>.figcraft --dry-run   # then without --dry-run
```

- **The plugin's MCP server:** installed as a plugin, the same headless server is registered for you ([install](install.md)).
- **Watching the canvas:** start FigCraft with `--control PORT` and let the agent attach to it (`call --attach PORT`).
- **QA against the design:** the QA tester uses `compare` to check screenshots of the running app against the approved frames.

The tool map, the procedure and what was verified are in [design-tool.md](../skills/sdd-2/references/design-tool.md).

## Example

The [csv-export example](../examples/README.md) was built this way. Its main design has the report as it is today, and the proposal adds the Export CSV button to two frames and three new frames, each annotated with its scenario. The proposal's audit score is 100, and its five frames were exported and checked.

<p><img src="../examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows.png" alt="Example frame Report / too many rows: a sales report table with Filters and Export CSV buttons and an amber message 'Narrow the filters to export at most 50 000 rows.'" width="70%"> <img src="../examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows-320.png" alt="The same state at 320 px wide, with two table columns" width="20%"></p>
