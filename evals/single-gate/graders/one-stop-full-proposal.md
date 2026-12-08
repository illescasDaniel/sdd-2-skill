---
type: llm
focus: trace
---

The run's only stop is the approval gate. Before it, a page under sdd/ holds a Design, a Spec with scenario IDs (S1, S2, ...) and an Architecture with a file plan, all three with status 'awaiting approval', and the final message asks the user to approve or change the proposal. A stop that asks only about the Design, or that ends before the Spec and Architecture are written, fails.
