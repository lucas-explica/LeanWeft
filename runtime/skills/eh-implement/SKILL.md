---
name: eh-implement
description: Implement an approved requirement
disable-model-invocation: true
---

Read the installed LeanWeft runtime rule (`.claude/rules/eh-runtime.md` or `AGENTS.md`) if available and not already loaded.
Read relevant project instructions/profile first. If material scope or design decisions are unresolved, stop for clarification; a greenfield bootstrap uses eh-init instructions if available. Do not treat an approved design as authorization for installs or external calls. Use focused searches and reuse prior evidence. Preserve user changes. Define acceptance criteria and invariants; reuse existing patterns. Implement a vertical slice with minimal code and focused tests. Run checks. Avoid new abstractions or dependencies without need and approval.
If local learning is enabled in the profile, apply the learning limits below only for material new facts or state; otherwise do not write memory. Memory caps: PROJECT.md ~2200 characters; LEARNINGS.md <= 10 evidence-backed bullets; STATE.md <= 150 words with goal, decisions, changed paths, actual checks, blockers and next action. No rewrite if no meaningful delta. If memory writes are disabled or absent, ask only if persistence is necessary; otherwise return a compact summary.

Task: $ARGUMENTS
