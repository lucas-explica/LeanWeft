---
name: eh-deliver
description: Validate acceptance criteria and summarize delivery
disable-model-invocation: true
---

Respect runtime; preserve scope and user changes.
Compare the final diff and observable outcome against approved intent, exclusions and acceptance criteria; flag scope drift rather than expanding scope. Inspect final diff and run relevant safe checks not already run on this version. Report acceptance criteria, changed paths, actual checks, residual risks and next steps. No commit or push unless authorized. Follow runtime learning policy.

Task: $ARGUMENTS
