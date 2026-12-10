---
name: eh-init
description: Bootstrap an approved new project into a runnable, tested first vertical slice
disable-model-invocation: true
---

Respect runtime and repository instructions. Verify the approved scope, architecture, first slice and permission to edit. If approvals or material decisions are missing, stop and resolve them first. Inspect the target directory and git status if available; distinguish harness metadata and docs from application code. If application code exists, preserve it and use the existing-project workflow unless the user explicitly authorizes a different target. Never overwrite unrelated files.

- List the minimal files, commands and dependency changes required. Ask for missing authorization for installs, network, secrets, external services, permissions or destructive operations; approval of a design alone does not authorize these. Do not invent credentials or use production resources.
- Create the smallest runnable project consistent with the approved stack and first slice. Include only required config, ignore rules, example environment without secrets, entrypoint, test(s) and a short local run/check README. Add containers, CI, migrations or infrastructure only if justified by the approved scope. Use the standard library/existing tooling where sufficient.
- Verify with the smallest meaningful local build/run/test and acceptance criteria. If tools are unavailable or a command fails, report actual results and blocker; do not claim success or repeat identical failures. If possible add a focused regression for the first material invariant.
- Report changed paths, actual checks, residual risks and next slice. Update verified PROJECT facts and checkpoint only under existing learning authorization. Planning docs remain separate from learned facts. Do not commit/push/deploy unless explicitly authorized.

For continued product development, use the roadmap one approved slice at a time with the existing implement/solve/test/review/deliver workflow. Stop for new material ambiguity or unauthorized actions; skip ceremonies that do not improve correctness.

Task: $ARGUMENTS
