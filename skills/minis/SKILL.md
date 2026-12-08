---
name: minis
description: 'Use when SDD is adopted for a small or medium change with no new API, schema, job or auth: approve one short FigCraft or Mermaid design and 1-7 checks, then build test-first with one quick check.'
license: MIT
metadata:
  author: Daniel Illescas Romero <illescas.daniel@protonmail.com>
  version: "0.4.0"
  tags: [spec-driven-development, markdown, figcraft, small-changes, single-approval]
---

# SDD 2 minis: mini phases for a small change for a small change

## Purpose

Small and medium changes still change the product, so the design must change with them: otherwise `sdd/design.figcraft` stops matching the app. This skill keeps the parts of `sdd-2` that keep the design current and the result checked, and drops the rest. The user approves one short **mini proposal**: what changes and why, the changed FigCraft frames or one Mermaid diagram, and 1 to 7 acceptance checks. Then the agent builds test-first, one fresh checker verifies the checks, and an accepted UI change is merged into the main design.

The page is `sdd/<change>.md` with frontmatter `sdd-kind: mini` and four tabs: **Design, Spec** (the acceptance checks), **Verify, Approvals**. It is a subset of the full `sdd-2` page, so it can be promoted without a rewrite. Approval happens in chat; nothing on the page counts as approval.

This skill uses the scripts of its sibling skill `sdd-2`: below, `<sdd-2>` is the folder `../sdd-2` next to this skill's folder (in the plugin, both live under `skills/`).

## Size check: mini or full

Answer each trigger against the change and the code, before drafting. Any **yes** means the change is a full feature: tell the user which trigger and use the `sdd-2` skill instead. If the user asks for the full skill, use it whatever the answers.

1. It adds an API endpoint, route, CLI command, event or public library interface, or breaks an existing one. A backwards-compatible addition, such as a new optional flag, field or parameter, is not a trigger.
2. It changes a data schema, stored format or migration.
3. It touches authentication, authorization, secrets or another trust boundary.
4. It adds a dependency, external service, background job or service.
5. It adds or changes more than 2 screens, or needs more than 7 acceptance checks.

A change with no visible or behavioural effect (a typo, a refactor, a bug fix that restores approved behaviour) needs neither skill. A change to how the UI looks, however small, uses this one, so the design stays current.

## Instructions

1. **Start.** Read project instructions, the main design and the code the change touches. Answer the size check. If a trigger fires, stop here and switch to `sdd-2`.
2. **Draft.** Copy `assets/change.md` to `sdd/<change>.md`. In Design's glance: what changes and why in one or two sentences, the `**Size check:**` line with your answers, and the visual:
   - **UI:** `python3 <sdd-2>/scripts/figcraft.py propose <change>`, then change only the affected frames on the branch, in every state the change touches, with real copy, headless by default (`<sdd-2>/references/design-tool.md`, steps 2 to 5). List the frames in the frame table with a check ID each.
   - **System:** one Mermaid diagram of the part that changes (sequence for interactions, flowchart or state for logic), with failure IDs `F1`, `F2` (`<sdd-2>/references/design-visuals.md`).
   In Spec's glance: 1 to 7 acceptance checks `S1`, `S2` as one-line Given/When/Then with concrete values; every `F#` has a check. In Spec's report: the files to touch, what is out of scope. Questions go under `#### Open questions` with a recommended answer each.
3. **Present.** Run the checks below, then render the `proposal` view (Design and Spec glances, then the gate) and stop. Each round of feedback changes the design file first, then the page, then renders again, until the user approves and nothing is open.
4. **Approve.** Record the approval in the Approvals tab (date, content, the user's words) and set Design and Spec to `approved`. For UI, `figcraft.py export sdd/design/<change>.figcraft --out sdd/assets/<change>/design`, embed the PNGs and record the first 12 characters of `design_sha256` on the `**Design file:**` line. From here the user is not asked anything else, except for the stops below.
5. **Build test-first.** A test for each check where it can be automated, failing for the right reason before the code; then the code, in small steps, until the tests and the project's quality gate pass. Write "How to run" in Spec's report. A check that cannot be automated is labelled manual, never done.
6. **Quick check.** Spawn one fresh subagent with [agents/checker.md](agents/checker.md), following `<sdd-2>/references/reviewer-context.md`. Pass it the page path, the diff base, "How to run", the design file and exports for UI, and a 10-minute limit. Triage its findings with `<sdd-2>/references/finding-resolution.md`: fix what holds up (a failing test first) in one fix round, rerun the gate, and do not respawn the checker. If no fresh subagent is available, run the checker's steps yourself and label the result "not independent".
7. **Hand over.** Fill the Verify tab: the checker's `Verdict: PASS` or `Verdict: NEEDS WORK` line and the sentence under it, pasted verbatim; status `pass` or `needs work` to match the verdict (never `done` while a check is unmet); a table of checks with result and evidence, the findings with their disposition, what was fixed after the check, what nobody verified. Render it and stop on its gate. For UI, once the user accepts, run `figcraft.py merge sdd/design/<change>.figcraft --dry-run`, then without it. A conflict goes to the user; never choose a side yourself. Record the merge and the main design's new hash in Verify.

**Stops after approval.** Stop and ask only when: the action is destructive or leaves the sandbox (deleting data you did not create, production, real credentials, publishing, deploying, pushing without authorization); the approved checks or design turn out wrong or incomplete in a way that changes behaviour (show the finding and a proposed change, and ask for a new approval row); or a size-check trigger turns out to fire. For the last one, propose promoting the page.

**Promote to sdd-2.** Remove `sdd-kind: mini`, add the Architecture and Build tabs from `<sdd-2>/assets/feature.md`, move the files list into Architecture, extend Spec to `<sdd-2>/references/spec-contents.md`, and continue with the `sdd-2` skill from its proposal step. The design branch and the checks carry over; the approval does not.

## Checks and rendering

```bash
python3 <sdd-2>/scripts/md_view.py --check sdd/<change>.md
python3 <sdd-2>/scripts/figcraft.py audit sdd/design/<change>.figcraft     # UI only
python3 <sdd-2>/scripts/figcraft.py check sdd/<change>.md                  # UI only
python3 <sdd-2>/scripts/md_view.py sdd/<change>.md proposal --out /tmp/sdd-<change>-proposal.html
python3 <sdd-2>/scripts/md_view.py sdd/<change>.md verify --out /tmp/sdd-<change>-verify.html
```

Fix every error the lint reports before each stop. On a mini page it also requires the `**Size check:**` line and 1 to 7 checks, and warns when a page outgrows them.

**Host rule:** a host with an HTML renderer (Claude desktop, T3 Code, Codex) always gets the HTML view, never Markdown. Check ToolSearch and the host instructions before deciding a host has none, call the renderer, and use `--format md` only on a host with no HTML renderer at all or after the renderer returned an error that you quote in chat.

Rendering means the host's renderer call; writing the `--out` file is not rendering. In the Claude desktop app, load `mcp__visualize__read_me` and `mcp__visualize__show_widget` through ToolSearch if deferred, call `read_me` once, then `show_widget` with the file's contents byte for byte. In T3 Code, call `html_render` with the file's `path`. In Codex, write the file into the visualization directory and put `visualize{"path":"ABSOLUTE_PATH"}` on its own line. Deliver the view as is: no paraphrase of the gate and no hand-written summary in its place. The full rules are under "Rendering in chat" in `<sdd-2>/SKILL.md`.

## Examples

- "Add a Copy link button to the share dialog": one screen changed, no trigger fires. Mini: a FigCraft branch with three frames and three checks, as in `assets/change.md`.
- "Retry the webhook call twice before giving up": no screen and no new interface. Mini: one sequence diagram with its failure ID, and checks for the retry and the final failure.
- "Save each greeting in a SQLite table": trigger 2 (a schema) fires, so it goes to `sdd-2`.

## Requirements

- The `sdd-2` skill folder next to this one (the plugin installs both) and Python 3.
- FigCraft for UI changes: `python3 <sdd-2>/scripts/figcraft.py locate`. Without it, say so at the start and ask, as `sdd-2` does; describing a screen in text is not a design.
- A host that can spawn a fresh subagent; otherwise the quick check is labelled "not independent".

## Limitations

- The lint checks that the size check is answered and counts the checks; whether the answers are true is your judgement, and the user sees them before approving.
- One checker that reads and runs is lighter than the black-box QA and code review of `sdd-2`, and the rules after approval are enforced by instructions only.

## Troubleshooting

- The lint says Architecture or Build is missing: the frontmatter lacks `sdd-kind: mini`.
- `figcraft.py` exits 3: no FigCraft CLI was found; see `<sdd-2>/references/design-tool.md`, Setup.
- The proposal view is over 12 KB: shorten the glances, or render `design` and `spec` one at a time.

**Anti-patterns:** skipping the size check; a UI change with no FigCraft edit; more than one diagram where one explains the change; checks without concrete values; writing your own overall PASS; respawning the checker for a better verdict; a gate that ends with only a generated file and no render call.
