# Examples

## csv-export

The skill's worked example (`skills/sdd-2/assets/feature.md`) taken to the approved state, with a real FigCraft design.

| Path | What it is |
|---|---|
| [`csv-export/design-steps.json`](csv-export/design-steps.json) | The FigCraft MCP tool calls that build the design: five frames with auto layout, scenario annotations, `design.fix`, `design.audit`, a screenshot and the save |
| [`csv-export/sdd/csv-export.md`](csv-export/sdd/csv-export.md) | The feature page after the one approval: Design, Spec and Architecture approved, exports embedded, build not started |
| [`csv-export/sdd/design/csv-export.figcraft`](csv-export/sdd/design/csv-export.figcraft) | The design file; open it in FigCraft |
| [`csv-export/sdd/assets/csv-export/design/`](csv-export/sdd/assets/csv-export/design/) | The exported frames and `manifest.json` (hashes of each PNG and of the design file) |

Rebuild it headless (FigCraft 0.20.0 or later must be installed; see `skills/sdd-2/references/design-tool.md`):

```bash
cd examples/csv-export
python3 ../../skills/sdd-2/scripts/figcraft.py call design-steps.json --root sdd
python3 ../../skills/sdd-2/scripts/figcraft.py audit sdd/design/csv-export.figcraft
python3 ../../skills/sdd-2/scripts/figcraft.py export sdd/design/csv-export.figcraft --out sdd/assets/csv-export/design
python3 ../../skills/sdd-2/scripts/figcraft.py check sdd/csv-export.md
python3 ../../skills/sdd-2/scripts/md_view.py --check sdd/csv-export.md
```

A rebuilt `.figcraft` file may not be byte-identical to the committed one; if its hash differs from the one on the page's `**Design file:**` line, `check` warns. The exported PNGs were identical across two exports of the same file.

![Report / too many rows: the inline row-limit message under the toolbar](csv-export/sdd/assets/csv-export/design/report-too-many-rows.png)
