# System diagrams in Mermaid

For features without a UI, and for the system side of fullstack features, the design is Mermaid diagrams in the page. Mermaid is text, so it diffs well and GitHub and IDE previews draw it. Pick every diagram type the change needs; one diagram that tries to show everything shows nothing. Each diagram gets a one-line `Figure:` caption saying what to look for.

| Question the reader has | Diagram |
|---|---|
| Who calls whom, in what order, and what happens on failure? | `sequenceDiagram`, with `alt`/`else` for failure IDs and `Note over` for side effects |
| What decisions does the logic make? | `flowchart TD` |
| Which parts exist, and how do they depend on each other? | `flowchart LR` with `subgraph` for boundaries; or `C4Context`/`C4Container` for several systems |
| What lifecycle does a thing go through (job, order, UI mode)? | `stateDiagram-v2`, with the failure states |
| What are the types and interfaces? | `classDiagram` |
| What is stored and how is it related? | `erDiagram` |
| What does the user go through across screens? | `journey`, or a `flowchart` over the design frames |
| Where does untrusted data cross into trusted code? | a `flowchart` with a `subgraph` per trust zone and the validations on the edges |

Typical sets: an API feature gets a sequence diagram for the main path with the failure paths, a state diagram if there is a lifecycle, an ER or class diagram for new data, and a component flowchart in Architecture. A CLI gets a flowchart of its decisions and a transcript table. A job gets a state diagram, a sequence diagram of its retries and an idempotence note.

## Colour convention

Mark what changes, using the same classes in every diagram, so the reader sees the change at once:

```mermaid
flowchart LR
  classDef ex fill:#dbeafe,stroke:#3b82f6
  classDef new fill:#dcfce7,stroke:#22c55e
  classDef chg fill:#fef3c7,stroke:#f59e0b
  classDef def fill:#ede9fe,stroke:#8b5cf6,stroke-dasharray:4 3
  A[Existing]:::ex --> B[New]:::new --> C[Changed]:::chg --> D[Deferred]:::def
```

Blue is existing, green is new, amber is changed, dashed violet is deferred. Failure paths use stable IDs in the labels (`F1`, `F2`).

## Rules

- Real names: actual components, endpoints, files and error codes, not "Service A".
- The first line of a block is the diagram type (the lint checks this); `%%` comments and a `---` config block may precede it.
- Keep each diagram readable at chat width: about a dozen nodes, or split it.
- No HTML labels, no links to remote resources, no scripts.
- Run `python3 <skill-dir>/scripts/mermaid_check.py sdd/<feature>.md` to parse every block, and `--out-dir sdd/assets/<feature>/diagrams` when the user wants the drawn versions.
- The chat view draws each Mermaid block in the widget (Mermaid loaded from esm.sh, on a white card with a fixed light theme, so set no `color:` in `classDef`). If the host blocks scripts it shows the source instead; say where the drawn version is when that happens.
