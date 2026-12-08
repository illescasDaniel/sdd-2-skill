# Workflow

The phase rules for the Markdown page. `SKILL.md` gives the steps; this file holds the rules for each. Companions: `references/spec-contents.md`, `references/design-tool.md`, `references/design-visuals.md`, `references/reviewer-context.md`, `references/finding-resolution.md`, `references/markdown-page.md` and the agents in `agents/`.

"Render" below means the host's renderer call (Rendering in chat in `SKILL.md`), made in the same turn. **Host rule:** a host with an HTML renderer (Claude desktop, T3 Code, Codex) always gets the HTML view, never Markdown. Check ToolSearch and the host instructions before deciding a host has none, call the renderer, and use `--format md` only on a host with no HTML renderer at all or after the renderer returned an error that you quote in chat.

The shape: one human checkpoint at the start, none in the middle, a report at the end. A checkpoint belongs where a mistake costs the most, and here that is before the build, so the proposal gets the user's full attention and the build gets none of it. The three stops below keep the unattended part safe.

## 1. Proposal: Design, Spec and Architecture, approved once

Write the three tabs in one pass. Do not write production source, tests or migrations before approval; the only files created are the page, design-tool content, exported frames and Mermaid output.

**Design tab** holds what the user sees and decides:

- The user outcome, a concrete example and boundaries.
- **UI features:** the full design in the FigCraft file `sdd/design/<feature>.figcraft`, exactly as the user expects the final result: every screen the feature adds or changes, in every state it touches (default, empty, loading, error, success, disabled), real copy, the viewports that matter, and the flows between them. The page lists the frames. No mock-up shortcuts: a state that is not designed is not decided. See `references/design-tool.md`. Without a UI, say `**UI design:** N/A - <reason>`.
- **System features:** Mermaid diagrams of the change, using every type it needs (`references/design-visuals.md`), with stable failure IDs `F1`, `F2`, never renumbered.
- A walkthrough of the success and failure paths: concrete inputs, outputs, error codes, ownership and side effects for backend, CLI, library and jobs; the states each path reaches for UI; for fullstack, which response causes which screen state.
- **Alternatives and reuse:** the simplest viable approach against the proposal, including doing nothing when that is meaningful. Search the source for existing components before proposing new ones, and record paths, symbols and search scope (or the limitation).
- **Current system:** source-backed current behaviour separated from the proposed change, citing paths and symbols; unknowns labelled unknown.
- Out of scope, and **open questions** (`#### Open questions` in the glance, each with options and a recommended answer, stable IDs `Q1`, `Q2`).

**Spec tab** holds everything the later checks compare against, in full: `references/spec-contents.md`. It is not a summary of the design; it is the design restated as testable contracts, scenarios and decisions, so that the code reviewer and the QA tester have a reference that does not depend on the design tool.

**Architecture tab** holds how it is built: the dependency diagram, interface diffs, ownership, the file plan (Create, Modify, Delete or Reuse, repository-relative paths, including entry points, config and fixtures), trust boundaries, test approach, migration order. Create only the types, interfaces and ports the plan needs; no adapters or bodies. Match the project's architecture. Check claims about current files and APIs against source and mark proposed additions as proposed, so a file that does not exist yet is not mistaken for a defect. Explain every difference from the design.

**Mirror rule.** Design, Spec and Architecture are one proposal in three views. Whenever one changes, change the others in the same turn: a new frame or state gets a scenario and a test plan row; a new failure gets an ID, a scenario and a diagram path; a moved file or interface updates the architecture diagram and the file plan. When feedback changes the design, update the design file first, then the page. Before every render, read the three glances next to each other and fix any disagreement; the lint reports missing failure and scenario IDs, and `figcraft.py check` reports frames that the page and the design file do not both list.

**Iterate.** Render the `proposal` view and end the turn on Design's single `**Gate:**` line: a summary of the spec, the open questions, the design so far, the architecture. Treat each round of feedback as a change request against the three tabs, answer the open questions it settles, and render again. Do not start building because the user sounds satisfied: the proposal is approved when the user says so and no open question is left. A question the user declines to answer becomes a recorded assumption in the Spec, stated plainly, before approval.

**Approve.** Record the approval in the Approvals tab (gate, date, approved content, the user's words) and set Design, Spec and Architecture to `approved`. Export the design frames with `figcraft.py export` into `sdd/assets/<feature>/design/`, embed them, and record the design file's hash from `manifest.json` (`references/design-tool.md`). Proposed values (thresholds, copy, limits) become approved only now.

## 2. Autonomous run

After approval the agent works without the user: build, verify, fix, hand over. Routine choices (names, helper structure, equivalent algorithms) stay with the agent. The user is not asked about them.

**Stops.** The agent stops and asks only when:

1. **The action is destructive or leaves the sandbox:** deleting or rewriting data the agent did not create, touching production, real credentials or shared services, spending money, publishing, deploying, installing system-wide, or committing and pushing when the project has not authorized it.
2. **The approved proposal is wrong or incomplete in a way that changes behaviour:** a contradiction, an impossible requirement, or a choice affecting behaviour, scope, contracts, migration, trust boundaries or approved UI that the proposal does not settle. Stop dependent work, show the finding and a proposed change to the owning tabs, and ask for approval again (a new row in Approvals, with the added cost). Pure wording fixes need no new approval. A second reopening of the same proposal hands the decision back to the user.
3. **A budget is spent** (below), so the agent reports instead of retrying.

Anything in the Spec's autonomy boundary overrides this list in the direction of asking more, never less.

**Build, test-first** (Build tab, no render of its own):

- Derive tests from the scenarios (and, for UI, from the design frames) and run them before implementing. Tell behavioural failures from setup or import failures; a test that fails because it cannot import is not yet a test.
- Implement in small chunks until the scenario tests and the project's documented quality gate pass. Use fast deterministic tests for core behaviour, and adapter, integration or UI tests where the requirement lives: an all-fakes suite cannot show real I/O or browser behaviour.
- Keep the traceability table honest: design path or state → scenario → test → code. Never mark a row done on manual-only verification; label it manual. Do not weaken a test to hide a mismatch.
- Write "How to run" in the Build tab (commands, URL or port, fixtures, data to seed, how to stop) so the QA tester can use the feature without reading code. The Build tab's result is the first row of the Verify scorecard.

## 3. Verification

Two fresh subagents run in parallel on the finished build, once each:

- **QA tester** (`agents/qa-tester.md`): black-box. It drives the running feature through its real interface (HTTP requests and responses, a GUI in a browser, a terminal session), never reads the code or the tests, and compares what it observes with the approved scenarios and, for UI, the exported design frames, measured with `figcraft.py compare` against the design file when FigCraft is available. Pass it the Design and Spec tabs, the design file path for UI, the "How to run" text, the scenario IDs, the evidence folder and a 20-minute limit; not the Architecture tab, the source or the tests.
- **Code reviewer** (`agents/code-reviewer.md`): reads the full Spec and Architecture, the diff (committed, staged, unstaged and relevant untracked work) and the tests. It may run the project's documented quality gate and the page lint once; it never runs the application and does not edit anything.

Both follow `references/reviewer-context.md` (fresh context, paths instead of reasoning, recorded completion). If fresh subagents are unavailable, say so, run the check yourself and label it "not independent". Never call self-review independent.

**Triage, then fix.** A finding is a claim to verify, not a fact (`references/finding-resolution.md`). For each Q# (QA) and G# (review) finding: confirm what can be proved from the diff, a test or the observed behaviour; treat runtime and cross-system claims as hypotheses until a test shows them. Then:

- A finding the approved spec already decides is an *implementation* finding: write a failing test that reproduces it, fix the code, see the test pass.
- A finding that shows the spec or design to be wrong, contradictory or impossible is a *requirement* finding: never fix it silently and never change the proposal on your own authority. It is Stop 2.
- Contest a finding with checkable evidence when it is wrong; decline one that is out of scope or immaterial, with the reason; leave open anything that cannot be made specific.

**Budget.** One verification round: the two reviewers once, and one fix round that applies every confirmed finding, runs the quality gate again and re-checks the affected scenarios yourself (labelled not independent, no new spawn). A second round (both reviewers again, one more fix round) happens only when the user asks for it in chat; say once that it costs another two subagent runs. After the budget, stop, record what was fixed, declined and still open, and hand over. Never re-run a reviewer just to get a better verdict.

**Handoff.** Render the Verify tab. It holds the reviewers' result lines pasted verbatim, a scorecard, a findings table with Q#/G# IDs, label, severity and status, what was fixed after the review and not re-reviewed, what nobody verified, the budget used, and the `**Gate:**` handoff line. Never write an overall PASS of your own, and never claim complete while requirements remain unmet. Publishing, deployment, installation and commits are separate actions that need their own authorization.

**Merge the design (UI).** When the user accepts the handoff, run `figcraft.py merge sdd/design/<feature>.figcraft --dry-run`, then without `--dry-run`. It merges the proposal into `sdd/design.figcraft` and keeps what other features merged since. If it reports a conflict (the same layer changed on both sides), show both sides and ask the user which one wins, then pass their answer with `--resolve`. Never choose a side yourself. Record the merge and the main design's new hash in Verify.

## Approvals tab

Record only approvals actually received in chat: gate (Proposal, or Proposal revision N), date, approved content, the user's words. A hash of the approved tabs is optional and identifies what was approved, not what the page shows now. Later status or traceability edits are not approvals. A reviewer's result is never an approval. The table's rules are in `references/markdown-page.md`.
