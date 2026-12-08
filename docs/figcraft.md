# Designing in FigCraft

[FigCraft](https://github.com/storytold/figcraft) is an open-source native design app with a CLI and an MCP server. The skill drives it **headless** by default: no window, and file access confined to the project's `sdd/` folder.

```bash
python3 skills/sdd-2/scripts/figcraft.py locate                                    # finds figcraft-cli or the AppImage
python3 skills/sdd-2/scripts/figcraft.py call steps.json --root sdd                # MCP tool calls in one headless session
python3 skills/sdd-2/scripts/figcraft.py audit sdd/design/<feature>.figcraft       # FigCraft's design review
python3 skills/sdd-2/scripts/figcraft.py export sdd/design/<feature>.figcraft --out sdd/assets/<feature>/design
python3 skills/sdd-2/scripts/figcraft.py check sdd/<feature>.md                    # page frame table vs design file and exports
python3 skills/sdd-2/scripts/figcraft.py compare sdd/design/<feature>.figcraft --frame NAME --image capture.png
```

- **The plugin's MCP server:** installed as a plugin, the same headless server is registered for you ([install](install.md)).
- **Watching the canvas:** start FigCraft with `--control PORT` and let the agent attach to it (`call --attach PORT`).
- **QA against the design:** the QA tester uses `compare` to check screenshots of the running app against the approved frames.

The tool map, the procedure and what was verified are in [design-tool.md](../skills/sdd-2/references/design-tool.md).

## Example

The [csv-export example](../examples/README.md) was built this way. It has five frames annotated with their scenarios, an audit score of 100, and the frames were exported and checked.

<p><img src="../examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows.png" alt="Example frame Report / too many rows: a sales report table with Filters and Export CSV buttons and an amber message 'Narrow the filters to export at most 50 000 rows.'" width="70%"> <img src="../examples/csv-export/sdd/assets/csv-export/design/report-too-many-rows-320.png" alt="The same state at 320 px wide, with two table columns" width="20%"></p>
