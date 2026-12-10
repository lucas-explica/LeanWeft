---
name: eh-test
description: Create focused regression or behavior tests
disable-model-invocation: true
---

Respect runtime; preserve scope and user changes.
Use existing framework and fixtures. Assert observable behavior and side effects; cover happy path, rejection and material edge cases. Demonstrate RED before bug fix if feasible. Edit tests only; do not weaken assertions. For security-sensitive behavior include negative authorization/abuse tests relevant to the boundary; use existing fixtures and no live targets. Run focused checks. Use test designer only when justified.

Task: $ARGUMENTS
