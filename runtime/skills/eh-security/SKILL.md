---
name: eh-security
description: Assess, design, audit, fix or harden application security within authorized scope
disable-model-invocation: true
---

Respect runtime. Read `references/security.md` or `../eh-solve/references/security.md` from the installed or trusted source layout. Default assess/audit is read-only; design proposes controls; fix/harden edits only authorized targets. Follow the applicable section and release criteria. For a material native audit candidate or supplied native findings, consult references/native-capabilities.md or ../eh-solve/references/native-capabilities.md; otherwise use the portable security procedure. No live targets, secret disclosure, installs, network, permission changes or automatic suppressions without separate authorization. If the reference is unavailable, report the gap and do not claim security validation.

Task: $ARGUMENTS
