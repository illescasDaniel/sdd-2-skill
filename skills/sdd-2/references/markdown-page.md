# Markdown page rules

The lint is `python3 <skill-dir>/scripts/md_view.py --check sdd/<feature>.md`. Exit 1 means errors; warnings are advisory.

The page is Markdown; the chat view is not. **Host rule:** a host with an HTML renderer (Claude desktop, T3 Code, Codex) always gets the HTML view, never Markdown. Check ToolSearch and the host instructions before deciding a host has none, call the renderer, and use `--format md` only on a host with no HTML renderer at all or after the renderer returned an error that you quote in chat.

## Errors the lint reports

- Frontmatter missing `sdd-id` (SDD-n), `sdd-summary`, `sdd-status` (in-progress, paused, done, dropped, superseded) or `sdd-updated` (YYYY-MM-DD).
- No `# Title`.
- A required tab is missing: Design, Spec, Architecture, Build, Verify, Approvals.
- A tab without a `> status: ...` line, or with a status outside the vocabulary.
- A tab without `### At a glance` (not required for Approvals) or without `### Detailed report`.
- Design or Verify without exactly one `**Gate:** ...` line in its glance; Spec, Architecture or Build with more than one.
- `### Detailed report` placed before `### At a glance`.
- A tab marked approved, done or pass that still contains TODO or TBD.
- A ```mermaid block that is empty or does not start with a diagram type.
- Design `approved` while: an item remains under `#### Open questions` in its glance, Spec or Architecture is not approved (or n/a), a failure `F#` of Design is missing from Spec, a scenario used in Design, Architecture, Build or Verify is not defined in Spec, the Approvals tab has no row, or a page with a `**Design file:**` line embeds no exported frame.
- A `<script>`, a remote image or resource, a remote `@import` or `url()`, a missing local image, or a duplicate `id`.

## Warnings

- Text between the tab heading and `### At a glance` (it is not shown in chat).
- Design (not n/a): no diagram in the glance, or neither a `**Design file:**` nor a `**UI design:** N/A - reason` line in the report.
- The mirror problems above, while the proposal is not yet approved.
- Open questions Q1, Q2 in the report but not in the glance.
- An SVG without a "Text equivalent" paragraph.

## Mini pages

A page with `sdd-kind: mini` in its frontmatter (the `minis` skill) needs only Design, Spec, Verify and Approvals, and its proposal view shows Design and Spec. The lint also wants a `**Size check:** ...` line in Design's glance and 1 to 7 scenarios (acceptance checks) in Spec: a warning before approval, an error after it. More than 7 is a warning to promote the page. On approval Design and Spec must be approved, and Architecture too if the page has one. `sdd-kind` is `full` (the default) or `mini`.

## Open questions

The glance of Design lists open questions under `#### Open questions`, each as `**Q1.** question. Options: ... Recommended: ...`. When the user answers one, move it into the Design or Spec text as a decision and remove it from the list. The section says `None.` when nothing is open. The lint treats any other item under that heading as open.

## Verify

The Verify tab holds the reviewers' results and the findings.

- **Glance:** the code reviewer's verdict line and the QA result line, pasted verbatim; a scorecard (build gate, QA scenarios, each review criterion); a findings table with `Q#`/`G#` IDs, label, severity, disposition and status; under it, what was fixed after the review and not re-reviewed; not verified; the budget used (two subagent runs and one fix round by default; a second round only on the user's request); and the handoff `**Gate:**` line.
- **Detailed report:** the QA scenario runs, then the reviewer's criteria, scenario map and findings, each with its disposition.
- **Pasting:** demote any `#`, `##` or `###` heading in a report to `####`, the only change allowed to reviewer text, because the lint starts a new tab at a `## ` line. If pasted text contains TODO or TBD, keep it and set the tab's status from the reviewer's verdict line (`needs work` unless the reviewer says PASS).
- Never write an overall PASS of your own, and never rewrite a reviewer's text, severity, label or verdict beyond the demotion above.

## Approvals

Record only approvals received in chat, one table row each: gate (Proposal, or Proposal revision N), date, approved content, the user's words. A review result or a self-check is never an approval.
