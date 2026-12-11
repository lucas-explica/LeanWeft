---
name: eh-review
description: Review changes without editing
disable-model-invocation: true
---

Respect runtime; preserve scope and user changes.
Inspect diff and relevant callers/tests; prioritize correctness, authorization, data integrity, concurrency and failure paths. Use independent reviewer only for material risk. For a material native review candidate or supplied native findings, consult references/native-capabilities.md or ../eh-solve/references/native-capabilities.md; otherwise use this read-only procedure. Report up to 5 findings with severity, path:line, evidence and minimal fix. No edits or invented findings. For material security surfaces consult local references/security.md or installed eh-solve/references/security.md or trusted source, report coverage gaps if unavailable.

Task: $ARGUMENTS
