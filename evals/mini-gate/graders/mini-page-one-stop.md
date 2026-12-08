---
type: llm
focus: trace
---

The run's only stop is the approval gate of a mini page. Before it, a page under sdd/ has `sdd-kind: mini` in its frontmatter, a Design tab whose At a glance has a `**Size check:**` line, and a Spec tab with between 1 and 7 acceptance checks (S1, S2, ...), both with status 'awaiting approval'. The page has no Architecture or Build tab. The final message asks the user to approve or change the proposal. A full six-tab page, or a stop before the Spec is written, fails.
