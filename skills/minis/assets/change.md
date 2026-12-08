---
sdd-id: SDD-002
sdd-kind: mini
sdd-summary: Add a Copy link button next to the share URL
sdd-status: in-progress
sdd-updated: 2026-12-08
sdd-covers: []
---

# Copy the share link

Worked example: copy this file to `sdd/<change>.md`, replace the content and keep every tab. Design and Spec are written together and approved once. A tab that does not apply gets `> status: n/a` and a reason, never a deleted section.

## Design

> status: awaiting approval

### At a glance

The share dialog gets a **Copy link** button, so users stop selecting the URL by hand.

**Size check:** no new endpoint, route, command or public interface; no schema or migration; no auth, secrets or trust boundary; no new dependency, job or service; 1 screen changed; 3 checks. A mini change.

| Frame (design file) | Change | Check |
|---|---|---|
| `Share / default` | changed: Copy link button after the URL field | S1 |
| `Share / copied` | new: the button reads "Copied" for 2 s | S1 |
| `Share / copy failed` | new: inline "Select the link and press Ctrl+C" (F1) | S2 (F1) |

```mermaid
flowchart LR
  A[Share / default] -->|Copy link| B[Share / copied]
  A -->|clipboard refused, F1| C[Share / copy failed]
  B -->|after 2 s| A
```

Figure: one button, two outcomes; F1 changes nothing but the message.

#### Open questions

**Q1.** Also copy on Enter in the URL field? Options: no (recommended, keeps Enter for the dialog) or yes.

**Gate:** Reply **approved** to build it, or tell me what to change. Nothing is built before you approve.

### Detailed report

**Design file:** `design/copy-share-link.figcraft` (FigCraft proposal: branch `copy-share-link` of the main design `design.figcraft`; paths relative to this page), sha256 `<first 12 characters, recorded at approval>`. `figcraft.py merge` merges it into `design.figcraft` after the handoff.

| Frame | Change | Viewport | Scenario |
|---|---|---|---|
| `Share / default` | changed: Copy link button | 480 px | S1 |
| `Share / copied` | new | 480 px | S1 |
| `Share / copy failed` | new | 480 px | S2 (F1) |

Current system: the dialog renders the URL in a read-only field (`src/share/dialog.py`, `render_dialog`). Reuse: the existing `Button` component and `ui.clipboard.write_text`.

#### Checks run on this page

None yet.

## Spec

> status: awaiting approval

### At a glance

Acceptance checks (1 to 7). The build turns each into a test where it can; the checker verifies every one.

| ID | Check |
|---|---|
| S1 | Given the share dialog for `https://ex.am/p/42`, when the user clicks Copy link, then the clipboard holds exactly that URL and the button reads "Copied" for 2 s |
| S2 (F1) | Given the browser refuses clipboard access, when the user clicks Copy link, then "Select the link and press Ctrl+C" shows under the field and the URL stays selected |
| S3 | Given a keyboard user, when they tab to Copy link and press Space, then S1 happens and focus stays on the button |

### Detailed report

**Files:** modify `src/share/dialog.py` and `tests/test_share_dialog.py`; reuse `src/ui/clipboard.py`.

**Out of scope:** copying on Enter (Q1), share links in other screens.

**How to run:** filled in after the build: the command, URL or fixture that reaches the change.

## Verify

> status: not started

### At a glance

Not started: the quick check runs after the build.

**Gate:** Read this report and reply **accept** to hand the change over, or ask for changes.

### Detailed report

Not started.

## Approvals

> status: n/a

### At a glance

The record stays empty until the user approves in chat. Add one row per approval received.

### Detailed report

| Gate | Date | Approved content | The user's words |
|---|---|---|---|
| (none yet) | | | |
