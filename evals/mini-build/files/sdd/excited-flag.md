---
sdd-id: SDD-001
sdd-kind: mini
sdd-summary: An --excited option that ends the greeting with an exclamation mark
sdd-status: in-progress
sdd-updated: 2026-12-07
sdd-covers: [greet.py]
---

# Excited greeting

## Design

> status: approved

### At a glance

`greet --excited` prints `hello!`; without the option the output stays `hello`.

**Size check:** no new command (an option on the existing one); no schema or stored format; no auth or trust boundary; no new dependency, job or service; no screens; 3 checks. A mini change.

```mermaid
flowchart LR
  A[greet.py argv] -->|--excited| B["prints hello!"]
  A -->|no option| C[prints hello]
  A -->|unknown option, F1| D[usage on stderr, exit 2]
```

Figure: one option, two outputs; F1 is an unknown option.

#### Open questions

None.

**Gate:** Approved 2026-12-07 (see Approvals).

### Detailed report

**UI design:** N/A - command-line only.

Current system: `greet.py` `main` prints `hello` and ignores its arguments.

#### Checks run on this page

`md_view.py --check`: 0 errors.

## Spec

> status: approved

### At a glance

| ID | Check |
|---|---|
| S1 | Given no arguments, when `python3 greet.py` runs, then stdout is exactly `hello\n` and the exit code is 0 |
| S2 | Given `--excited`, when `python3 greet.py --excited` runs, then stdout is exactly `hello!\n` and the exit code is 0 |
| S3 (F1) | Given `--loud`, when `python3 greet.py --loud` runs, then stdout is empty, stderr starts with `usage:` and the exit code is 2 |

### Detailed report

**Files:** modify `greet.py`; add `tests/test_greet.py`. `tests/golden/greet.txt` stays as it is.

**Out of scope:** other punctuation, combining options.

**How to run:** `python3 greet.py [--excited]` from the project root; tests with `python3 -m unittest discover -s tests`.

## Verify

> status: not started

### At a glance

Not started: the quick check runs after the build.

**Gate:** Read this report and reply **accept** to hand the change over, or ask for changes.

### Detailed report

Not started.

## Approvals

> status: done

### At a glance

One approval, for the mini proposal.

### Detailed report

| Gate | Date | Approved content | The user's words |
|---|---|---|---|
| Proposal | 2026-12-07 | Design, Spec | "approved" |
