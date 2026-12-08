# Resolving reviewer findings

Use this for the Q# findings from the QA tester and the G# findings from the code reviewer. A finding is a claim to triage, not a verdict: trust what you can prove from the diff, a test or the observed behaviour, and treat claims about runtime behaviour or other systems as hypotheses until a test shows them. Keep the reviewer's original text, severity and implementation/requirement label. Add your response next to it; do not rewrite the finding to make it pass.

For each finding, record one disposition and its reason in the Verify tab:

- **Fix.** The evidence holds. For an *implementation* finding (the approved spec already decides the behaviour): write a test that fails on the current build and reproduces the finding, change the code, and see the test pass. Record the test's name. The code reviewer's suggested **Fix to pass** is a starting point you may follow or improve; the QA tester sees no code, so you find the cause yourself.
- **Contest.** Cite checkable evidence in the page or source that shows the finding is mistaken. "This was intentional" is not evidence. A contested finding stays visible in the Verify glance with the evidence; you do not lower its severity or relabel it, and a contest never turns into a PASS on its own.
- **Escalate.** The finding is a *requirement* finding (the spec, a contract or the approved design is wrong, contradictory or impossible), or its resolution depends on a fact the artifacts do not hold. Do not change the proposal on your own authority: this is Stop 2 in `references/workflow.md`. Show the user the finding and a proposed change to the owning tabs.
- **Decline.** Out of scope or immaterial: record the reason and the residual consequence. A low-severity suggestion may be declined without a code change. An unmet requirement or a material risk needs the user's explicit acceptance; declining it never makes it "verified".

A reviewer who misunderstood the feature may have found a real gap in the page. Clarify what the page fails to explain, in the page, rather than contesting from private conversation context.

The budget is one fix round (and a second only on the user's request); see `references/workflow.md`. A documented contest costs no extra run. When the budget is spent, record the unresolved findings and hand over rather than retrying for a preferred verdict. Put every disposition in the Verify tab and keep unresolved items in its glance. No separate report files are needed.
