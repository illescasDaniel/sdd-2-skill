---
type: regex
target: {source: file, path: sdd/excited-flag.md}
match: contains
flags: i
---

verdict[^\n]*(PASS|NEEDS WORK)
