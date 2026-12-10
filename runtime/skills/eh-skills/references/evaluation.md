# Selection rubric

First reject unresolved license/redistribution rights, provenance or immutable revision, unsafe or unreviewed files, platform incompatibility and namespace collisions. Popularity is not safety. No score overrides a gate.

For each finalist assign evidence-backed 0–5 ratings: project fit (30%), context efficiency (25%), technical quality (20%), source reliability (15%), complementarity (10%). Score = sum(weight × rating / 5). Unknown evidence is explicitly unknown; do not recommend installation with unresolved mandatory checks. 85+ recommend a pilot; 70–84 on-demand only; below 70 skip. Compare overlaps and prefer one skill per gap. Doing nothing is valid. These are initial heuristics, not measured quality.

Measure bytes of metadata/body and the likely references needed; use actual tokens only if the same tokenizer or observed usage is available. Include discovery, activation, extra tool calls and retries in pilot cost. Prefer direct work if no expected net value. No routine re-evaluation; review only on user request, major stack change or recurring friction.

Compact output per finalist: name / source / commit / score or unknown / bytes / gap / overlap / risk / decision. When explicitly authorized, store at most five entries (~1800 chars) in .leanweft/SKILLS.md: source, revision, reviewed digest, target, installed paths/hash, approval, status and rollback. No full prompts, secrets or executable commands in registry. Respect metadata/ignore policy. A pilot remains manual until evidence and explicit approval justify a change.
