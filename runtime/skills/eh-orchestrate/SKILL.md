---
name: eh-orchestrate
description: Compatibility route for complex tasks; prefer eh-solve
disable-model-invocation: true
---
Use the installed eh-solve workflow if available, or its source in a trusted LeanWeft checkout; do not recursively invoke routers. If unavailable, respect runtime: clarify blockers, plan the smallest slice, obtain required approvals, execute and verify. Consult references/capabilities.md for concrete gaps only. Preserve read-only/tests-only scope. Report evidence and gaps.

Task: $ARGUMENTS
