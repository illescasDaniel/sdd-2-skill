# What a complete spec contains

The Spec tab is read twice after approval: by the code reviewer, who checks the code against it, and by the QA tester, who checks the running feature against it. Neither can ask the user what was meant. Write each item so that someone who has not seen the conversation could test it. Where the agent cannot source a value, make it an open question with a recommendation in the Design tab instead of inventing a number.

The checklist follows the Anthropic Partner Academy CCDV-F course as summarised in a study guide dated 2 December 2026 (module M4, "Design doc: four decisions", and related modules). The guide says model names, prices and limits change often, so check anything about a specific model or API against current documentation before it goes into a spec.

## Always

1. **Contracts.** Each public interface, endpoint, command, message or screen: inputs, outputs, errors, side effects, ownership of state, compatibility with what exists.
2. **Scenarios** `S1`, `S2`, ... in Given/When/Then form with stable IDs, each defined on a line that starts with its ID and the failures it covers (`- **S2 (F1).** Given ...` or a table row `| S2 (F1) | ...`; the lint counts only these as definitions), covering success, every failure ID, boundary validation, recovery, partial progress and cancellation where they apply. Every design frame or state and every failure ID maps to at least one scenario. Every scenario has an observable outcome: a value, a response, a screen state, a file, an exit code. Qualities come with a measure: not "fast" but "under 2 s for 50 000 rows"; the lint flags quality words with no number. A value nobody has decided yet is written `{{what is missing}}`, never guessed; the lint refuses the approval while one remains.
3. **Success criteria.** Specific and measurable, each with its verification level: unit (plain code), functional (one call or one screen), integration (the seam between components, where silent failures hide) or end-to-end (the whole workflow). Coverage of edge cases beats a few polished cases. Check behaviour, not only shape: a response can match its schema and still be wrong.
4. **Failure handling.** For each failure ID, say whether the same request could succeed later:
   - *Retriable* (timeouts, overload, rate limits, temporary unavailability): back off, honour any retry-after, cap the attempts, and do not stack your own retries on a client library that already retries.
   - *Terminal* (invalid input, missing permission, not found): fail fast with a clear error and change nothing.
   - When unsure which it is, treat it as terminal.
   - A refusal or policy rejection that arrives as a normal response is failed fast and logged, never retried.
   - A failing tool or step returns an explicit error, never an empty result.
   Also state what the user or caller sees, what state is left behind, and how to recover.
5. **Performance and resource budget.** Set the reliability floor first (for example a latency ceiling and a retry cap), then tune cost above it. Latency is measured from where the user is, with a realistic payload, not from a developer laptop. Name what is instrumented: latency, error rate, resource use, and for paid services tokens or cost per call.
6. **Trust boundary and validation.** Every seam between components is a trust boundary, and content that crosses one is data, not instructions. List the inputs that come from outside (users, files, other services, fetched pages, tool output), validate them at the boundary, scope each component to least privilege, pass secrets by reference and never inline them. A security rule is enforced in code, a permission or a hook, not by a sentence in a prompt or a convention in a document.
7. **Compatibility, rollout and rollback.** What existing behaviour, data and callers stay intact; migration order; how to roll back (keep the prior version available); pin versions of what ships, and gate promotion on a check against a baseline.
8. **Autonomy boundary.** What the agent may do alone after approval, and what it must stop and ask about. The default stops are in `references/workflow.md` (Stops); add the project-specific ones here: files or directories that need a human, destructive commands, anything that touches production or real credentials, and sensitive code (authentication, payments, migrations) that a person should read in the final diff because an agent must not be the only gate on it.
9. **Out of scope and recorded assumptions.** What the feature deliberately does not do, and every question the user left to the agent, stated as an assumption.
10. **Traceability.** One table: design frame or path → scenario → planned verification → actual test and code (pending until they exist).

## When the feature calls an LLM

Add these, each with its reason. They are the course's current guidance; verify specifics against the current API documentation.

- **Model and effort.** Start from a mid-tier model and move up or down only on evidence from the feature's own evals; effort, not sampling temperature, is the dial on current models. Pin the full model ID, not an alias, keep the prior version for rollback, and rerun the evals before upgrading.
- **Evals as success criteria.** Cases that mirror real inputs and edge cases, an expected behaviour and a grader per case: exact match where one answer is right, code-graded checks for structure and ranges, an LLM judge only for open-ended output, calibrated against human-labelled cases. Expect a low first score and iterate one lever at a time.
- **Output shape.** If the output must be structured, use constrained decoding or strict tool schemas, and still check correctness: the shape is guaranteed, the content is not.
- **Limits.** Size the output cap for reasoning plus answer (thinking tokens share it); count tokens on the target model; stop reasons other than a normal end of turn (truncation, refusal, context overflow) each have a handling path.
- **Prompt and context.** Long inputs first and the question last, instructions that say what to do and why, examples only when the evals need them, context management for long runs.
- **Agent loops.** Exit conditions that do not depend on the model deciding to stop, a human checkpoint before destructive calls, tool descriptions that say when to use and when not to, and a small tool set. A single call, then a workflow, then an agent: start with the simplest that passes.
