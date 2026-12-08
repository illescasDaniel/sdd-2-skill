# Examples

## csv-export

The skill's worked example (`skills/sdd-2/assets/feature.md`) taken to the approved state, with a real FigCraft design.

| Path | What it is |
|---|---|
| [`csv-export/app-steps.json`](csv-export/app-steps.json) | The FigCraft MCP tool calls that build the main design: the report as it is before the feature, at 1280 and 320 px |
| [`csv-export/design-steps.json`](csv-export/design-steps.json) | The calls that build the proposal on its branch: find the two report frames and add the Export CSV button to each, draw three new frames, annotate the scenarios, `design.fix`, `design.audit`, a screenshot and the save |
| [`csv-export/sdd/csv-export.md`](csv-export/sdd/csv-export.md) | The feature page after the one approval: Design, Spec and Architecture approved, exports embedded, build not started |
| [`csv-export/sdd/design.figcraft`](csv-export/sdd/design.figcraft) | The main design, not yet merged with the feature |
| [`csv-export/sdd/design/csv-export.figcraft`](csv-export/sdd/design/csv-export.figcraft) | The proposal: the main design plus branch `csv-export`; open it in FigCraft and switch to the branch |
| [`csv-export/sdd/assets/csv-export/design/`](csv-export/sdd/assets/csv-export/design/) | The exported frames the proposal adds or changes, and `manifest.json` (hashes of each PNG and of the design file) |

Rebuild it headless (FigCraft 0.20.0 or later must be installed; see `skills/sdd-2/references/design-tool.md`):

```bash
cd examples/csv-export
python3 ../../skills/sdd-2/scripts/figcraft.py call app-steps.json --root sdd
python3 ../../skills/sdd-2/scripts/figcraft.py propose csv-export
python3 ../../skills/sdd-2/scripts/figcraft.py call design-steps.json --root sdd --branch sdd/design/csv-export.figcraft
python3 ../../skills/sdd-2/scripts/figcraft.py audit sdd/design/csv-export.figcraft
python3 ../../skills/sdd-2/scripts/figcraft.py export sdd/design/csv-export.figcraft --out sdd/assets/csv-export/design
python3 ../../skills/sdd-2/scripts/figcraft.py check sdd/csv-export.md
python3 ../../skills/sdd-2/scripts/md_view.py --check sdd/csv-export.md
```

The rebuild starts from scratch, so move the committed `sdd/design.figcraft`, `sdd/design/csv-export.figcraft` and exports aside first: `propose` refuses to overwrite a proposal. After the build and the handoff, `figcraft.py merge sdd/design/csv-export.figcraft` would merge the feature into `sdd/design.figcraft`; the committed example stops before that.

A rebuilt `.figcraft` file may not be byte-identical to the committed one; if its hash differs from the one on the page's `**Design file:**` line, `check` warns. The exported PNGs were identical across two exports of the same file.

![Report / too many rows: the inline row-limit message under the toolbar](csv-export/sdd/assets/csv-export/design/report-too-many-rows.png)
