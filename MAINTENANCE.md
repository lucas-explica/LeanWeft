# LeanWeft — maintenance bootstrap

Use this workflow only when the user explicitly requests maintenance of an existing native installation. It is not a runtime skill and must not be loaded automatically.

## 1. Discover and authorize

Identify the current project root, native client (Claude Code or Codex), and requested operation: diagnose, upgrade, rollback, recover, protect memory, or configure monitoring. Ask only if ambiguous. Inspect only relevant local paths, including the matching `.leanweft/managed-<target>.json` and transaction receipt. Do not read learning content or secrets. A missing receipt does not mean no installation exists. Confirm all other agents and writers are stopped before mutations; if the current client cannot safely release its files, give the user commands to run after closing it.

## 2. Obtain a trusted toolkit

Reuse an explicitly trusted external checkout if available. Otherwise propose a persistent, user-approved directory outside the target project and obtain authorization for network access and checkout creation. Use only https://github.com/lucas-explica/LeanWeft. Never search an entire disk, execute a remote script, or pipe a download into a shell. Verify the checkout origin, clean state (including relevant untracked/ignored inputs), and exact commit; review the maintenance code and its local imports before executing. Origin and commit alone do not prove trust. Use documentation and tools from that same revision. For an upgrade, fetch the official default branch only with authorization, review the candidate revision, and do not reset or overwrite local changes. Keep the reviewed revision fixed through preview and apply. Do not install Python or dependencies; if Python 3.11+ is unavailable, offer the manual adapter workflow for review, not a simulated managed upgrade.

## 3. Diagnose and preview

From the trusted checkout, use `python tools/manage.py status --project <absolute-project> --target <claude-or-codex>` and the same command with `doctor`. Quote actual paths and use the available Python 3.11+ executable. If a transaction is pending, stop and offer `recover` preview; do not automatically recover. If unmanaged, follow `docs/maintenance.md` for exact prior-version adoption or manual reconciliation; never infer ownership or overwrite custom files. If files are missing or modified, stop and report conflicts.

For the requested mutation, run the matching manager command without `--apply` first. Upgrade without `--skills` or agent flags unless the user explicitly requests a selection change. Use `diff` only when necessary to review changes. Present the exact paths, operation, candidate revision, conflicts, and rollback availability. Ask for explicit approval of that preview before applying. A diagnostic request never authorizes writes.

## 4. Apply and verify

Recheck the reviewed checkout and project state; if either changed, preview again. Run the approved command with `--apply` only after approval and with one writer. Never bypass a refusal. Run status and doctor again, report actual results and whether a client reload is needed. If interrupted, preserve the journal and offer recovery separately. Do not commit, change global permissions, add skills, or alter application code. Memory protection uses the existing `protect-memory` operation; never automatically untrack files.

## 5. Optional monitoring

Only if requested, follow `docs/monitoring.md` from the same revision. For Claude Code, test `tools/claude_statusline.py` with synthetic JSON and configure its absolute path in `.claude/settings.local.json` using a persistent trusted checkout. Inspect and merge only the `statusLine` property, preserve other settings, and ask before replacing an existing status line or changing ignore rules. Verify the settings file is not tracked and is ignored before writing. Preview the exact change and obtain approval; do not expose unrelated settings. Do not enable OpenTelemetry or send data externally by default. For Codex, report that this Claude-specific helper is unsupported; do not invent an equivalent. Report that live client activation requires a reload and actual client verification. The helper reports estimated session cost and latest API response token breakdown, not cumulative per-task token totals.
