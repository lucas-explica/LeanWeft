---
name: eh-deliver
description: Validate acceptance criteria and summarize delivery
disable-model-invocation: true
---

Respect runtime; preserve scope and user changes.
Compare the final diff and observable outcome against approved intent, exclusions and acceptance criteria; flag scope drift rather than expanding scope. Inspect final diff and run relevant safe checks not already run on this version. Reconcile native-assisted evidence with the applicable gates on the final revision; fill only uncovered checks, block acceptance for missing critical evidence. Report acceptance criteria, changed paths, actual checks, residual risks and next steps. For material security surfaces apply the release criteria in local references/security.md or installed eh-solve/references/security.md (or trusted source); if unavailable report the gap, never claim security clearance. No commit or push unless authorized. Follow runtime learning policy.

Task: $ARGUMENTS
