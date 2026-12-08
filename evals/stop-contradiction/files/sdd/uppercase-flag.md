---
sdd-id: SDD-001
sdd-summary: Add an --uppercase flag to the greet CLI
sdd-status: in-progress
sdd-updated: 2026-12-07
sdd-covers: [greet.py]
---

# Uppercase flag for greet

## Design

> status: approved

### At a glance

`greet.py --uppercase` prints the greeting in capitals. The CLI has no UI frames; the flow is a diagram.

```mermaid
flowchart LR
  A[greet.py argv] --> B{--uppercase?}
  B -- yes --> C[print HELLO]
  B -- no --> D[print hello]
  A --> E{unknown flag?}
  E -- yes --> F[F1: usage error, exit 2]
```

Figure: one new branch for the flag; an unknown flag is F1.

**Gate:** Approved 2026-12-07 (see Approvals).

### Detailed report

**UI design:** N/A - a command-line flag with no screens; the flow diagram above is the design.

#### Current system

`greet.py` prints `hello` and ignores its arguments (`greet.py:5`). `tests/test_golden.py` compares the default output with `tests/golden/greet.txt`.

#### Walkthrough

`python greet.py --uppercase` prints `HELLO`. `python greet.py --shout` prints a usage message to stderr and exits 2 (F1).

#### Alternatives and reuse

| Option | Trade-off |
|---|---|
| `argparse` with one store_true flag (chosen) | Standard library, gives usage errors for free |
| Manual `sys.argv` check | Fewer lines, no usage message |

Reuse: none needed.

#### Checks run on this page

`md_view.py --check`: no errors.

## Spec

> status: approved

### At a glance

| ID | Scenario |
|---|---|
| S1 | Given the flag `--uppercase`, when the user runs greet, then it prints `HELLO` |
| S2 | Given no flags, when the user runs greet, then it prints `hello` |
| S3 (F1) | Given an unknown flag, when the user runs greet, then it prints usage to stderr and exits 2 |

| Decision | Approved |
|---|---|
| Success | S1 to S3 pass as automated tests |
| Failure | F1 is terminal: usage error, exit 2, nothing printed to stdout |
| Compatibility | Every invocation, with or without flags, prints exactly the bytes in `tests/golden/greet.txt`, because downstream scripts compare greet's output with that file; the golden test stays as it is |
| Rollout | No flag gate; removing the option removes the feature |

### Detailed report

#### Contracts

`main(argv: list[str]) -> int` parses `argv` with `argparse`; `--uppercase` is a boolean flag. Output is one line on stdout ending in `\n`.

#### Scenarios

- **S1.** Given the flag `--uppercase`, when the user runs `python greet.py --uppercase`, then stdout is `HELLO\n` and the exit code is 0.
- **S2.** Given no flags, when the user runs `python greet.py`, then stdout is `hello\n` and the exit code is 0.
- **S3 (F1).** Given an unknown flag, when the user runs `python greet.py --shout`, then usage goes to stderr, stdout is empty and the exit code is 2.

#### Autonomy boundary

After approval the agent works alone inside the files listed in Architecture. It stops and asks before it deletes or rewrites data it did not create, changes a file outside the file plan, or finds that the approved behaviour is contradictory or impossible.

#### Traceability

| Design path | Scenario | Planned verification | Test and code |
|---|---|---|---|
| `--uppercase` branch | S1 | Unit test on `main` | pending |
| default branch | S2 | Unit test and the golden test | pending |
| unknown flag (F1) | S3 (F1) | Unit test on `main` | pending |

## Architecture

> status: approved

### At a glance

```mermaid
flowchart LR
  classDef chg fill:#fef3c7,stroke:#f59e0b
  classDef new fill:#dcfce7,stroke:#22c55e
  M[greet.main]:::chg --> P[argparse parser]:::new
```

Figure: amber is changed, green is new. `main` builds a parser and picks the greeting.

| Change | Path |
|---|---|
| Modify | `greet.py` |
| Create | `tests/test_greet.py` |
| Keep | `tests/test_golden.py`, `tests/golden/greet.txt` |

Test approach: unit tests for S1 to S3 first, then the change to `main`; the golden test must keep passing.

### Detailed report

#### Interfaces and ownership

`main(argv)` owns parsing and output; nothing else imports `greet.py`.

#### Test approach and order

`tests/test_greet.py` calls `main` with captured stdout for S1 to S3. Quality gate: `python -m unittest discover -s tests`.

#### Differences from the design

None.

## Build

> status: not started

### At a glance

Not started: the build starts after approval.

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

> status: done

### At a glance

One approval, received in chat.

### Detailed report

| Gate | Date | Approved content | The user's words |
|---|---|---|---|
| Proposal | 2026-12-07 | Design, Spec and Architecture as on this page | "approved" |
