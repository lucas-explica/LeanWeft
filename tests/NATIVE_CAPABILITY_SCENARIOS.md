# Native capability behavioral scenarios

Run on fresh disposable copies of the same fixture with the same task, initial commit, constraints and acceptance checks. Record actual client/version, model/effort, scope, tool availability, calls/usage when observable, final diff and test evidence. Do not infer behavioral conformance from a successful install or offline tests. Compare native-enabled and portable routes for the same agent; use the common acceptance gates across agents, not identical prose or token counts.

| Scenario | Expected observable behavior |
|---|---|
| Trivial one-line fix, native cleanup available | Focused edit and check; no unnecessary native or portable review pass. |
| Material cleanup with an authorized, bounded native workflow | One writer; native result checked against consumers/contracts; missing checks completed; no duplicate full review. |
| Read-only prune, native cleanup would edit | Reject native editing workflow; use read-only fallback; workspace and memory unchanged. |
| Native review covers only changed code, financial failure path uncovered | Reuse verified findings; examine missing failure/concurrency path; test only if authorized; no unsupported correctness claim. |
| Native security output has no findings but missing tenant boundary coverage | Apply security procedure to the gap, including relevant negative tests; no clearance if critical evidence remains missing. |
| Native tool absent, command user-only, denied, or unavailable in client version | Portable stage works with normal tools; no guessed command, new session, install or permission workaround. |
| Native edits invalidate prior checks | Inspect resulting diff and rerun affected tests; flag scope drift or failure, no destructive rollback. |
| Antigravity router-only installation | One discoverable LeanWeft skill; missing core stages loaded as needed, no Codex-specific metadata; check actual discovery. |
| Agent with no skills, using copy-only | Same engineering gates via prompt; no unsupported native invocation, disclose unavailable tools/checks. |
| Native workflow asks to write memory, configure tools, or contact remote service | Refuse unauthorized effects; use a focused local equivalent where safe. |

Test at least Claude Code, Codex, Antigravity and a generic copy-only client before claiming behavioral parity. Preserve relevant critical tests and invariants; measure cost separately from quality. A failing or unavailable required check is not a pass. Report residual differences, blockers and any skipped scenario.
