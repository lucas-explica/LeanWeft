---
name: eh-architect
description: Propose proportionate architecture and a vertical-slice roadmap for a clarified product or major feature
disable-model-invocation: true
---

Respect runtime policy. Use the approved product scope or relevant feature requirements from chat or `.leanweft/PRODUCT.md` if present. If a material product decision is unresolved, return to discovery. Inspect existing architecture only when relevant. Do not modify application code, install dependencies or call external services in this phase.

- Choose the simplest viable architecture and stack; justify material decisions by constraints and consider a cheaper/simpler alternative. Avoid mandatory services, speculative abstractions and microservices unless evidence requires them. For material architecture/UI or reuse gaps consult the installed eh-solve craft/reuse references or trusted checkout when available. Distinguish proposed decisions from observed facts.
- Define boundaries, data ownership and lifecycle, primary contracts, failure modes, security/privacy and test strategy. Include deployment, observability, accessibility, reliability and cost only to the depth the product requires. Identify assumptions requiring verification, not invented version compatibility or guarantees.
- Define a thin first vertical slice (input → behavior → observable outcome), a reproducible local run/check, and ordered later slices with acceptance criteria, dependencies and checkpoints. Include rollback/migration considerations when applicable.
- Present material tradeoffs and required authorizations (including exact proposed dependencies, external access or paid services). Seek approval unless explicitly delegated within bounds. Do not bootstrap against a draft or unresolved blocker. One read-only `eh-architect` specialist is optional for consequential independent review; main agent owns decisions.

With explicit planning-metadata authorization, persist approved/draft decisions and rationale in `.leanweft/ARCHITECTURE.md` and ordered slices in `.leanweft/ROADMAP.md` (or relevant existing project docs). Otherwise return in chat. Keep only actionable details; reuse existing docs, do not create duplicates. Never record proposed architecture as verified PROJECT facts. Next: bootstrap if authorized, or scoped implementation for an existing project.

Task: $ARGUMENTS
