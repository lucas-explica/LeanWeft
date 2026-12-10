# Propose proportionate architecture and a vertical-slice roadmap for a clarified product or major feature

Respect runtime and repository instructions.
Use approved product scope or relevant feature requirements (chat or .leanweft/PRODUCT.md). If a material product decision is unresolved, return to discovery. Inspect only relevant existing architecture and runtimes now; do not modify application code, install dependencies or call external services without approval.

- Choose the simplest viable design and stack within constraints; compare a cheaper/simpler alternative and justify tradeoffs, including total operating and maintenance cost. Respect fixed choices; revisit only when new evidence materially changes feasibility. Avoid speculative layers, services and abstractions. Consult craft/reuse references only for material gaps. Separate proposals from verified facts; defer reversible decisions to the last responsible moment.
- Define boundaries, data ownership and lifecycle, primary contracts, failure modes, security/privacy and test strategy. Include deployment, observability, accessibility, reliability and cost to the depth required. Verify version compatibility when relevant and authorized; label unresolved assumptions.
- Define a thin first vertical slice (input → behavior → observable outcome), reproducible local run/check and later ordered slices with acceptance, dependencies and checkpoints. Include rollback/migration where applicable.
- Present material tradeoffs and necessary action permissions (exact dependencies, network, paid services). Obtain material design approval unless delegated within bounds. Do not bootstrap against a draft or unresolved blocker. One independent read-only specialist only if material value justifies it; main agent owns decisions.
- With planning-metadata permission, update .leanweft/ARCHITECTURE.md and ROADMAP.md or existing docs. Keep draft/approved distinct from verified PROJECT facts. Otherwise use chat. Next: bootstrap if authorized, or scoped implementation.

Task: [describe]
