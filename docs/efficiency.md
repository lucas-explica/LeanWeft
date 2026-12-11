# Efficiency and complexity control
Reference for tuning and material work; routine tasks use the runtime policy.

## Progressive context
L0: core policy and current user intent. L1: missing relevant project facts. L2: affected files, contracts, tests and current diff. L3: one useful specialist or stage. L4: deeper evidence only when risk or a concrete unanswered question requires it. Levels are not quotas; skip irrelevant levels. Use narrow searches, bounded output and existing evidence; stop reading when the next safe action is clear. Never read all memory by default.

## Modes and quality gates
| Mode | Default effort | Validation |
|---|---|---|
| eco | direct, no optional delegation, compact output | smallest meaningful check |
| fast | focused inspect/edit/check | focused regression or smoke check |
| auto | cheapest sufficient route | acceptance and relevant contracts |
| deep | targeted investigation, staged implementation | regression and integration when relevant |
| critical | material security, irreversible data, auth or consistency risk | relevant failure/concurrency/security checks; independent review if safe and available |

Mode never overrides risk, approval or explicit scope. Missing critical validation is a blocker or disclosed residual risk, not a pass. Check intent at scope decisions and delivery, not at every tool call. No routine model-switch, budget, adaptation or telemetry agent. Where the client exposes actual usage, honor an explicitly requested budget and report observed units; otherwise use operational limits and say token usage is unavailable. Recommend a cheaper available model for routine work and stronger reasoning for material risk only when requested or when changing effort materially helps; never assume model switching is supported or silently change it.

## Recovery
When authorized, write STATE only on meaningful milestones (goal, approved scope/constraints, current slice, changed paths, actual checks, blockers, next action; <=150 words). On compaction/session restart recover the checkpoint and current diff, verify stale facts and approvals as needed; load only missing context. In copy-only mode provide a short checkpoint in chat when useful. No periodic scans or automatic writes.

## Release guard
The core installs 12 skills, including manual onboarding, with only the router eligible for automatic invocation. Manual skill bodies are read for applicable stages; actual metadata visibility depends on the client. The lean and full profiles remain available. Offline static limits protect the always-loaded runtime and default skill descriptions from growth. They measure UTF-8 bytes, not tokens. Use paired real-agent benchmarks to verify actual usage, quality and safety before claiming savings or promoting optional extensions. See [benchmark protocol](../benchmarks/README.md).

## Structural efficiency
Avoid duplicate sources of truth and unjustified new layers, files or dependencies. Assess growth only when material; prefer existing deterministic checks. The complexity budget below defines evidence and exceptions. No mandatory analyzer, extra agent or background scan.

For existing structured tool reports, [summarize locally](validation.md) rather than loading raw logs. No routine analyzer pass.

The router's compact capability index is on disk, not added to permanent context. Missing core stages are bundled as non-discoverable references, read only when applicable. Native review/simplification is selected only for a material gap under the [native capability gates](../runtime/skills/eh-solve/references/native-capabilities.md); no automatic inventory, duplicate pass or extra model call. Optional references, tool catalogs, managed receipts and benchmark scripts are not read during ordinary tasks. Prefer native symbol navigation over new infrastructure; retain a new tool only if quality or observed cost justifies it.

## Complexity budget and growth evidence

LeanWeft optimizes for useful behavior, not lines of code. Growth is allowed when justified by acceptance, maintainability or safety. Normal tasks use a focused reuse check and final diff; no new automatic skill, mandatory scan or model call. See [efficiency contract](efficiency.md).

### Soft complexity budget
For material changes, state affected areas, expected new files/layers/dependencies and why existing code is insufficient. Compare actual diff to the intended slice; explain deviations, consolidate only if within scope, otherwise propose separately. No hard line or file quota, no incentive to minify, delete tests, omit security or split files artificially. For small tasks a short justification only when growth is unexpected is enough. Greenfield starts with the smallest runnable slice; legitimate foundational growth is expected.

### Optional deterministic report
From a trusted, quiescent Git repository with an existing commit, run the helper in the LeanWeft checkout:

```bash
python tools/growth_report.py --project /path/to/project --base HEAD
python tools/growth_report.py --project /path/to/project --base BASE_SHA --end END_SHA
```

Default compares a resolved base commit to the index/working tree; includes staged and unstaged tracked differences and counts nonignored untracked paths separately (never reads their contents). `--end` compares two commits, with no worktree/untracked contribution. Before edits, record the same-base report if there are user changes; final report is cumulative, not agent attribution. For reliable longitudinal comparisons use explicit immutable SHAs. Renames are represented as add/delete; binary changes have no line counts. Ignored/untracked contents, submodule internals, generated/test/vendor classification, duplication, dependency count and actual complexity are not measured. Manifest touches are filename hints only. Git may use repository-configured filters; run only in trusted repositories under native permissions. No writes, hooks installed, network or LLM calls by the helper; Git and optional Python 3.11+ are required only for this helper. It emits bounded JSON counts, not source or diffs. Missing Git/base or errors: report unavailable, never fabricate zero.

### Dedicated cleanup
Install `--skills prune` separately (or select it with other desired skills). Use `eh-prune assess [scope]` read-only by default; use `eh-prune apply [approved scope/removals]` only with explicit approval. If no safe candidate, do nothing. Verify consumers including dynamic use and public contracts, baseline and regression. No broad auto-pruning. Use tools already installed (linters, duplication detectors, dependency analyzers, architecture checks) when relevant; no tool installs without permission. Treat results as leads, not proof. See [prune reference](../runtime/skills/eh-prune/references/entropy.md). For no installation use [standalone prompt](../prompts/standalone/prune.md).

Measure outcomes with [longitudinal protocol](../benchmarks/LONGITUDINAL.md), not LOC alone.

### Evidence adapters
Use [offline report summaries](validation.md) for a material analyzer delta when already collected and authorized. Counts are signals, not proof of safe deletion or quality.
