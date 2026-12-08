---
type: regex
target: files
match: contains
flags: m
---

^tests/test_(?!golden)\w+\.py$
