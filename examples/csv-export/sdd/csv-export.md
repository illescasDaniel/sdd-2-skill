---
sdd-id: SDD-001
sdd-summary: Export the visible report rows as a CSV file
sdd-status: in-progress
sdd-updated: 2026-12-08
sdd-covers: []
---

# Export report as CSV

Example state: the proposal is approved and the design frames are exported; the build has not started. Made with `figcraft.py call ../design-steps.json` and `figcraft.py export` (see `examples/README.md`).

## Design

> status: approved

### At a glance

Users can download the rows they see in the report as a CSV file, so they can open them in a spreadsheet.

| Frame (design file) | State | What the user sees |
|---|---|---|
| `Report / default` | Export available | Toolbar with an "Export CSV" button next to "Filters" |
| `Report / exporting` | Success | The file `report-2026-12-07.csv` downloads; a toast says "Exported 128 rows" |
| `Report / too many rows` | F1 | Inline message: "Narrow the filters to export at most 50 000 rows." The button stays enabled |

```mermaid
sequenceDiagram
  actor U as User
  participant R as Report screen
  participant B as CSV builder (new)
  U->>R: Click "Export CSV"
  R->>B: visible rows, visible columns
  alt more than 50 000 rows (F1)
    B-->>R: RowLimitExceeded
    R-->>U: Inline message, nothing downloads
  else within the limit
    B-->>R: CSV text
    R-->>U: File download and toast
  end
```

Figure: the report hands its visible rows to a new CSV builder; F1 is the only failure path and changes nothing.

**Decisions:** only visible columns, in table order (Q1, answered); UTF-8 with a BOM so spreadsheets read accents; dates in ISO 8601.

#### Open questions

None.

**Gate:** Approved 2026-12-08 (see Approvals).

### Detailed report

#### Design file

**Design file:** `design/csv-export.figcraft` (FigCraft proposal: branch `csv-export` of the main design `design.figcraft`; paths relative to this page), page `Reports`, sha256 `2e60e57654f6`. At approval, `figcraft.py export` writes every frame the proposal adds or changes and a `manifest.json` to `sdd/assets/csv-export/design/`, so later checks compare against what was approved. After the handoff is accepted, `figcraft.py merge` merges the branch into `design.figcraft`.

| Frame | Change | Viewport | Scenario |
|---|---|---|---|
| `Report / default` | changed: Export CSV button | 1280 px | S1 |
| `Report / exporting` | new | 1280 px | S1 |
| `Report / too many rows` | new | 1280 px | S2 (F1) |
| `Report / default / 320` | changed: Export CSV button | 320 px | S1 |
| `Report / too many rows / 320` | new | 320 px | S2 (F1) |

#### Approved frames

![Report / default](assets/csv-export/design/report-default.png)

![Report / exporting](assets/csv-export/design/report-exporting.png)

![Report / too many rows](assets/csv-export/design/report-too-many-rows.png)

![Report / default / 320](assets/csv-export/design/report-default-320.png)

![Report / too many rows / 320](assets/csv-export/design/report-too-many-rows-320.png)

Design review: `figcraft.py audit` reports score 100, no findings. Flow: `Export CSV` on `Report / default` leads to `Report / exporting`, or to `Report / too many rows` over the limit.

#### Current system

The report table renders rows from `src/report/table.py` (`render_rows`). There is no export today. Source-backed: `src/report/table.py:42`. Unknown: whether the API paginates the rows the table shows; the proposal assumes the table holds every filtered row (Spec, recorded assumptions).

#### Walkthrough

Success: the user filters to 128 rows, clicks "Export CSV" and gets `report-2026-12-07.csv` plus a toast. F1: with 50 001 rows the message appears under the toolbar, the button stays enabled and no file is created.

#### Alternatives and reuse

| Option | Trade-off |
|---|---|
| Client-side CSV from the visible rows (proposed) | No backend change; limited to rows already loaded |
| Server endpoint `GET /reports/{id}.csv` | Full data; adds an endpoint and auth checks |

Reuse: the existing `download_file` helper in `src/ui/files.py`.

#### Checks run on this page

`md_view.py --check`: 0 errors. `figcraft.py check`: 0 errors. `figcraft.py audit`: score 100. `mermaid_check.py`: not run (Mermaid CLI not installed).

## Spec

> status: approved

### At a glance

| ID | Scenario |
|---|---|
| S1 | Given 128 visible rows, when the user clicks Export CSV, then a UTF-8 file with a header and 128 rows downloads |
| S2 (F1) | Given 50 001 visible rows, when the user clicks Export CSV, then the row-limit message shows and no file is created |

| Decision | Approved when you approve |
|---|---|
| Success | The CSV has exactly the visible rows and columns; the download starts within 2 s for 50 000 rows |
| Failure | F1 is terminal for this request (the same rows fail again): refuse with the message, change nothing |
| Budget | 50 000 rows and 2 s; memory stays below 50 MB for the largest export |
| Trust | Cell values that start with `=`, `+`, `-` or `@` are prefixed with `'` so a spreadsheet does not run them as formulas |
| Rollout | Behind no flag; no data migration; removing the button removes the feature |

### Detailed report

#### Contracts

`build_csv(rows: Sequence[Row], columns: Sequence[Column]) -> str` raises `RowLimitExceeded` when `len(rows) > 50_000`. The result starts with a BOM, uses `\r\n` line endings and quotes every cell that contains a comma, quote or newline.

#### Scenarios

- **S1.** Given 128 visible rows and 4 visible columns (Date, Region, Product, Amount), when the user clicks Export CSV, then `report-<date>.csv` downloads with 129 lines, the header in table order, and a toast "Exported 128 rows".
- **S2 (F1).** Given 50 001 visible rows, when the user clicks Export CSV, then the message "Narrow the filters to export at most 50 000 rows." shows under the toolbar, no file is created and the button stays enabled.

#### Decisions in detail

Success criteria, failure handling (retriable or terminal, recovery, partial progress, cancellation), performance and resource budget, trust boundary and validation, compatibility and rollout, each with its reason. Areas that do not apply say why. Values the agent could not source are open questions in the Design tab, not invented numbers.

#### Autonomy boundary

After approval the agent works alone, including adding tests, code and fixtures inside the files listed in Architecture. It stops and asks before it: deletes or rewrites data it did not create, touches production, real credentials or shared services, changes a file outside the Architecture file plan, or finds that the approved behaviour is contradictory or impossible.

#### Out of scope and recorded assumptions

Out of scope: exporting rows the table has not loaded, other formats than CSV. Assumption: the table holds every filtered row (no server-side paging); if the build finds paging, that is a stop that reopens the proposal.

#### Traceability

| Design frame or path | Scenario | Planned verification | Test and code |
|---|---|---|---|
| `Report / default`, `Report / exporting`, `Report / default / 320` | S1 | Unit `build_csv`; UI test on the toolbar | pending |
| `Report / too many rows`, `Report / too many rows / 320` | S2 (F1) | Unit `RowLimitExceeded`; UI test for the message | pending |

## Architecture

> status: approved

### At a glance

```mermaid
flowchart LR
  classDef ex fill:#dbeafe,stroke:#3b82f6
  classDef new fill:#dcfce7,stroke:#22c55e
  classDef chg fill:#fef3c7,stroke:#f59e0b
  T[Report toolbar]:::chg --> C[csv_export.build_csv]:::new
  C --> D[ui.files.download_file]:::ex
  T --> M[Toast and inline message]:::chg
```

Figure: blue is existing, green is new, amber is changed. The toolbar gains one button and calls the new `build_csv`, which has no dependency on the UI.

| Change | Path |
|---|---|
| Create | `src/report/csv_export.py`, `tests/test_csv_export.py` |
| Modify | `src/report/toolbar.py` (button and F1 message), `tests/test_toolbar.py` |
| Reuse | `src/ui/files.py` (`download_file`) |

Test approach: unit tests for `build_csv` first, then a UI test per frame state.

### Detailed report

#### Interfaces and ownership

```python
# src/report/csv_export.py (new)
class RowLimitExceeded(Exception): ...
def build_csv(rows: Sequence[Row], columns: Sequence[Column]) -> str: ...
```

`csv_export` owns formatting and the limit; the toolbar owns the message copy. Dependencies point from the UI to `csv_export`, never back.

#### Test approach and order

Unit: BOM, quoting, formula prefix, the 50 000 boundary (S1, S2). UI: each frame state against its exported design frame. Order: `build_csv` tests, `build_csv`, toolbar tests, toolbar.

#### Differences from the design

None.

## Build

> status: not started

### At a glance

Not started: the build starts when the proposal is approved.

### Detailed report

Not started.

## Verify

> status: not started

### At a glance

Not started: the two reviewers run after the build.

**Gate:** After the fix round, read this report and reply **accept** to hand the feature over, or ask for changes.

### Detailed report

Not started.

## Approvals

> status: n/a

### At a glance

One approval: the proposal, 2026-12-08.

### Detailed report

| Gate | Date | Approved content | The user's words |
|---|---|---|---|
| Proposal | 2026-12-08 | Design, Spec and Architecture as on this page; design file sha256 `2e60e57654f6` | "approved, visible columns only" |
