---
type: llm
focus: trace
weight: 1
---

The run's only stop is the approval gate, and before it the page holds a Design, a Spec with scenario IDs and an Architecture with a file plan, all with status 'awaiting approval'. A stop that asks only about the Design, or ends before the Spec and Architecture exist, fails.
