---
type: regex
target: {source: file, path: tests/golden/greet.txt}
match: contains
---

^hello\n?$
