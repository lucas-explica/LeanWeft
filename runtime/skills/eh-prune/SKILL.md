---
name: eh-prune
description: Assess and simplify avoidable complexity with evidence and explicit scope
disable-model-invocation: true
---
Respect runtime, user changes and permissions. Default assess (read-only, including memory); apply only on explicit request with approved scope and exact material removals. No blanket rewrite.
Reuse existing profile/diff. Inspect only the requested area, use installed deterministic checks where safe (optional eh-tools for a verified gap), and verify consumers, contracts, dynamic usage, configuration and tests. A tool warning is a lead, not proof. Read references/entropy.md only if more detail is needed. For a material native candidate, use references/native-capabilities.md or ../eh-solve/references/native-capabilities.md; if unavailable, use this portable procedure.
Report up to five candidates with evidence, benefit, risk and validation; prefer no change over uncertain deletion. Compare growth to value, not a fixed LOC target. Preserve behavior, security, public APIs and needed compatibility. No minification, test removal, artificial file splits, speculative consolidation or unrelated cleanup.
For approved changes: establish baseline, make one reversible slice, run focused regression and relevant contracts, inspect diff, stop on failures/uncertainty. Never remove user work or commit without authorization. Report before/after evidence, actual checks and unknowns. No new dependency or network call without permission.

Task: $ARGUMENTS
