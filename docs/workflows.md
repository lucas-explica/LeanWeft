# Workflows

`eh-solve` is the default entry point. Describe the task in normal language or invoke `/eh-solve` in Claude Code and `$eh-solve` in Codex. The engineering core also installs discover, architect, plan, init, implement, test, review, security, deliver, learn and onboard as manual skills. The router reads only applicable stages as guidance for the authorized task; a tests-only or read-only request keeps its narrower scope. Trivial tasks remain direct. See [application security](security.md) for risk-based controls. Product discovery, architecture and bootstrap share the bundled [procedure](../runtime/skills/eh-solve/references/greenfield.md); no optional installation is needed. For other gaps use an appropriate local reference or [standalone prompt](prompts.md).

| Task | Typical route |
|---|---|
| Developer onboarding | [5–10 minute brief / authorized Markdown guide](onboarding.md) → first task with AI |
| Small change | Inspect → edit → focused check |
| Bug | Reproduce → fix → regression check |
| Feature | Clarify acceptance → implement a small slice → validate |
| New product | Understand users/workflow → challenge and approve scope → approve architecture and actions → build first runnable slice → iterate |
| Refactoring / performance | Baseline → scoped change → compare behavior or measurements |
| Security | Assess/design → focused audit → authorized fix → verify → release decision |
| Review / investigation / plan | Read-only unless the user explicitly requests edits |

For a new product, do not choose a stack before material scope is clear and approved (or delegated). Ask only questions whose answers can change the next meaningful decision. Challenge conflicts and cumulative cost before approval; defer reversible details. A fixed stack is a constraint, not a product decision. Tests-only means tests only. Choose depth by risk, not by a mandatory sequence. For material changes consult the router's capability index and [task evidence](validation.md). Preserve existing contracts and do not weaken tests. Use [reuse guidance](reuse.md) before adding material dependencies or architecture. Stop after three unsuccessful corrections per issue, or earlier if there is no progress; retry only with new evidence.

The main agent owns writes and checks. One optional read-only specialist may help with consequential ambiguity, wide exploration, tricky invariants or independent review. Do not delegate by default. A justified native workflow may use multiple read-only reviewers only under the [native capability gates](../runtime/skills/eh-solve/references/native-capabilities.md). Keep the same stage gates and supplement missing coverage rather than running another full review. Native client permissions are authoritative.

## Context and project knowledge

Use targeted searches, approved project facts and existing checks. Consult only the optional reference needed for the task. See [efficiency](efficiency.md) for context, modes and complexity control. Keep verified project facts, approved planning decisions and current state separate; write metadata only with permission. [Learning](learning.md) covers observation, recovery and adaptation. External skills and tools follow [skills](skills.md) and [tools](tools.md).

## Examples

These tasks work with the default router or ordinary language; specialized commands require the corresponding installed skill.

```text
eh-solve auto Add CSV export; clarify access and data rules before implementation.
eh-solve deep Prevent duplicate processing on retries; reproduce, fix and validate.
eh-solve eco Correct the label; use the relevant file and focused check.
eh-solve Create a low-cost SaaS; clarify requirements and propose a runnable first slice.
```

Optional examples: `eh-review Inspect current changes; do not edit`, `eh-prune assess Identify redundant billing code; do not edit`, `eh-learn resume`, `eh-adapt propose Evaluate a recurring tenant-isolation regression`, `eh-skills discover Compare PostgreSQL migration skills; do not install`, and `eh-tools assess`. Use the native `/` or `$` prefix for installed skills. See [copy-ready prompts](prompts.md) for focused workflows.
